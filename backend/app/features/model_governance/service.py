import json
import ipaddress
import re
import socket
import time
import urllib.parse
import urllib.error
import urllib.request

from fastapi import HTTPException
from opentelemetry.trace import Status, StatusCode
from sqlalchemy.exc import IntegrityError

from app.core import cache
from app.core.config import settings
from app.core.observability import MODEL_CALLS, MODEL_DURATION, get_tracer
from app.core.request_context import get_current_tenant_id
from app.core.audit import record_security_event
from app.db.database import get_connection
from app.features.model_governance import repository
from app.features.model_governance.crypto import credential_hint, decrypt_credential, encrypt_credential
from app.features.model_governance.schemas import GenerateRequest

_PII_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b|\b(?:\+?\d[\d .()-]{7,}\d)\b", re.I)


def _cache_key(owner_id: str, kind: str) -> str:
    tenant_id = get_current_tenant_id()
    if not tenant_id:
        raise RuntimeError("Tenant context is required for model governance")
    return f"governance:{tenant_id}:{owner_id}:{kind}"


def _cached_owner_list(owner_id: str, kind: str, loader) -> list[dict]:
    key = _cache_key(owner_id, kind)
    cached = cache.get_json(key)
    if cached is not None:
        return cached
    records = loader()
    cache.set_json(key, records)
    return records


def _provider_response(record: dict) -> dict:
    return {
        "id": record["id"], "name": record["name"], "adapter": record["adapter"],
        "base_url": record["base_url"], "credential_configured": bool(record["credential_ciphertext"]),
        "credential_hint": record["credential_hint"], "is_active": bool(record["is_active"]),
        "created_at": record["created_at"],
    }


def create_provider(data, owner_id: str) -> dict:
    if data.adapter == "mock":
        if settings.environment.lower() == "production":
            raise HTTPException(400, "The mock provider is disabled in production")
        if data.base_url != "mock://local" or data.credential:
            raise HTTPException(422, "Mock provider requires base_url=mock://local and no credential")
    else:
        from urllib.parse import urlparse

        parsed = urlparse(data.base_url)
        if (
            parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment
        ):
            raise HTTPException(422, "Provider base_url must be an HTTPS URL without embedded credentials")
        if data.credential is None or not data.credential.strip():
            raise HTTPException(422, "Provider credential is required")
    ciphertext = encrypt_credential(data.credential) if data.credential else None
    try:
        record = repository.create_provider(
            owner_id, data.name, data.adapter, data.base_url, ciphertext,
            credential_hint(data.credential) if data.credential else None,
        )
    except IntegrityError as exc:
        if "uq_model_provider_owner_name" in str(exc) or "UNIQUE constraint failed" in str(exc):
            raise HTTPException(409, "Provider name already exists") from exc
        raise
    cache.delete(_cache_key(owner_id, "providers"))
    return _provider_response(record)


def list_providers(owner_id: str) -> list[dict]:
    return _cached_owner_list(
        owner_id,
        "providers",
        lambda: [
            _provider_response(row)
            for row in repository.list_owned("model_providers", owner_id)
        ],
    )


def rotate_provider_credential(provider_id: str, credential: str, owner_id: str) -> dict:
    record = repository.get_owned("model_providers", provider_id, owner_id)
    if not record or record["adapter"] != "openai_compatible":
        raise HTTPException(404, "OpenAI-compatible provider not found")
    updated = repository.rotate_provider_credential(
        provider_id, owner_id, encrypt_credential(credential), credential_hint(credential)
    )
    if updated is None:
        raise HTTPException(404, "OpenAI-compatible provider not found")
    cache.delete(_cache_key(owner_id, "providers"))
    return _provider_response(updated)


def create_model(data, owner_id: str) -> dict:
    provider = repository.get_owned("model_providers", data.provider_id, owner_id)
    if not provider or not provider["is_active"]:
        raise HTTPException(404, "Active provider not found")
    try:
        record = repository.create_model(owner_id, data)
    except IntegrityError as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(409, "Model version already exists for this provider") from exc
        raise
    cache.delete(_cache_key(owner_id, "models"))
    return record


def list_models(owner_id: str) -> list[dict]:
    return _cached_owner_list(
        owner_id, "models", lambda: repository.list_owned("governed_models", owner_id)
    )


def create_prompt(data, owner_id: str) -> dict:
    try:
        record = repository.create_prompt(owner_id, data)
    except IntegrityError as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(409, "Prompt version already exists") from exc
        raise
    cache.delete(_cache_key(owner_id, "prompts"))
    return record


def list_prompts(owner_id: str) -> list[dict]:
    return _cached_owner_list(
        owner_id, "prompts", lambda: repository.list_owned("prompt_versions", owner_id)
    )


def create_route(data, owner_id: str) -> dict:
    available = {model["id"] for model in repository.list_owned("governed_models", owner_id) if model["is_active"]}
    if any(model_id not in available for model_id in data.model_ids):
        raise HTTPException(404, "One or more active models were not found")
    try:
        result = repository.create_route(owner_id, data)
    except IntegrityError as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(409, "Route name already exists") from exc
        raise
    cache.delete(_cache_key(owner_id, "routes"))
    result["model_ids"] = json.loads(result.pop("model_ids_json"))
    result["fallback_enabled"] = bool(result["fallback_enabled"])
    return result


def list_routes(owner_id: str) -> list[dict]:
    def load_routes():
        routes = repository.list_owned("model_routes", owner_id)
        for route in routes:
            route["model_ids"] = json.loads(route.pop("model_ids_json"))
            route["fallback_enabled"] = bool(route["fallback_enabled"])
        return routes

    return _cached_owner_list(owner_id, "routes", load_routes)


def get_policy(owner_id: str) -> dict:
    key = _cache_key(owner_id, "policy")
    cached = cache.get_json(key)
    if cached is not None:
        return cached
    record = repository.get_policy(owner_id)
    policy = {**json.loads(record["policy_json"]), "updated_at": record["updated_at"]}
    cache.set_json(key, policy)
    return policy


def put_policy(policy, owner_id: str) -> dict:
    record = repository.put_policy(owner_id, policy.model_dump())
    updated = {**json.loads(record["policy_json"]), "updated_at": record["updated_at"]}
    cache.delete(_cache_key(owner_id, "policy"))
    return updated


def rotate_tenant_encryption_key(owner_id: str) -> dict:
    tenant_id = get_current_tenant_id()
    if not tenant_id:
        raise RuntimeError("Tenant context is required for credential rotation")
    with get_connection() as connection:
        providers = connection.execute(
            """SELECT id, credential_ciphertext FROM model_providers
            WHERE tenant_id = ? AND credential_ciphertext IS NOT NULL""",
            (tenant_id,),
        ).fetchall()
        webhooks = connection.execute(
            """SELECT id, secret_ciphertext FROM webhook_endpoints
            WHERE tenant_id = ?""",
            (tenant_id,),
        ).fetchall()
        try:
            provider_updates = [
                (encrypt_credential(decrypt_credential(row["credential_ciphertext"])), row["id"])
                for row in providers
            ]
            webhook_updates = [
                (encrypt_credential(decrypt_credential(row["secret_ciphertext"])), row["id"])
                for row in webhooks
            ]
        except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail="One or more stored secrets cannot be decrypted; configure the previous encryption key first",
            ) from exc
        for ciphertext, provider_id in provider_updates:
            connection.execute(
                """UPDATE model_providers SET credential_ciphertext = ?,
                updated_at = CURRENT_TIMESTAMP WHERE id = ? AND tenant_id = ?""",
                (ciphertext, provider_id, tenant_id),
            )
        for ciphertext, webhook_id in webhook_updates:
            connection.execute(
                """UPDATE webhook_endpoints SET secret_ciphertext = ?
                WHERE id = ? AND tenant_id = ?""",
                (ciphertext, webhook_id, tenant_id),
            )
    result = {
        "provider_credentials_rotated": len(provider_updates),
        "webhook_secrets_rotated": len(webhook_updates),
    }
    record_security_event(
        action="secret.rotate",
        target_type="tenant_credentials",
        actor_id=owner_id,
        tenant_id=tenant_id,
        details=result,
    )
    return result


def _apply_input_policy(value: str, policy: dict) -> tuple[str, list[str]]:
    decisions = []
    if len(value) > policy["max_input_characters"]:
        raise HTTPException(413, "Input exceeds the configured character limit")
    for term in policy["moderation_terms"] + policy["blocked_terms"]:
        if term and term.casefold() in value.casefold():
            raise HTTPException(422, "Input was blocked by a configured policy")
    if _PII_PATTERN.search(value):
        if policy["pii_action"] == "block":
            raise HTTPException(422, "Input contains personal information blocked by policy")
        if policy["pii_action"] == "redact":
            value = _PII_PATTERN.sub("[REDACTED]", value)
            decisions.append("input_pii_redacted")
        else:
            decisions.append("input_pii_allowed")
    return value, decisions


def _apply_output_policy(value: str, policy: dict, decisions: list[str]) -> str:
    if len(value) > policy["max_output_characters"]:
        raise HTTPException(502, "Provider output exceeds the configured character limit")
    for term in policy["moderation_terms"] + policy["blocked_terms"]:
        if term and term.casefold() in value.casefold():
            raise HTTPException(502, "Provider output was blocked by a configured policy")
    if _PII_PATTERN.search(value):
        if policy["pii_action"] == "block":
            raise HTTPException(502, "Provider output contains personal information blocked by policy")
        if policy["pii_action"] == "redact":
            value = _PII_PATTERN.sub("[REDACTED]", value)
            decisions.append("output_pii_redacted")
        else:
            decisions.append("output_pii_allowed")
    return value


def _render_input(data, owner_id: str) -> tuple[str, str | None, str]:
    prompt_id = data.prompt_version_id
    if prompt_id is None:
        return data.input or "", None, ""
    prompt = repository.get_owned("prompt_versions", prompt_id, owner_id)
    if not prompt:
        raise HTTPException(404, "Prompt version not found")
    template = prompt["user_template"]
    missing = set(re.findall(r"\{\{([A-Za-z_][A-Za-z0-9_]*)\}\}", template)) - data.variables.keys()
    if missing:
        raise HTTPException(422, "Missing prompt variables: " + ", ".join(sorted(missing)))
    rendered = re.sub(
        r"\{\{([A-Za-z_][A-Za-z0-9_]*)\}\}",
        lambda match: str(data.variables[match.group(1)]),
        template,
    )
    return rendered, prompt_id, prompt["system_prompt"]


def _provider_call(model: dict, input_text: str, system_prompt: str, data) -> tuple[str, int, int]:
    if model["adapter"] == "mock":
        return f"Mock response: {input_text}", max(1, len(input_text.split())), max(1, len(input_text.split()) + 2)
    if model["adapter"] != "openai_compatible":
        raise ValueError("Unsupported provider adapter")
    if not model["credential_ciphertext"]:
        raise ValueError("Provider credential is not configured")
    credential = decrypt_credential(model["credential_ciphertext"])
    parsed_url = urllib.parse.urlparse(model["base_url"])
    if parsed_url.scheme != "https" or not parsed_url.hostname or parsed_url.username or parsed_url.password:
        raise ValueError("Provider URL is invalid")
    try:
        addresses = socket.getaddrinfo(parsed_url.hostname, parsed_url.port or 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError("provider_host_resolution_failed") from exc
    if not addresses or any(not ipaddress.ip_address(item[4][0]).is_global for item in addresses):
        raise ValueError("provider_host_not_public")
    url = model["base_url"].rstrip("/") + "/chat/completions"
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": input_text})
    request_data = json.dumps({
        "model": model["provider_model"], "messages": messages,
        "temperature": data.temperature, "max_tokens": data.max_output_tokens,
    }).encode("utf-8")
    request = urllib.request.Request(
        url, data=request_data, headers={
            "Authorization": f"Bearer {credential}", "Content-Type": "application/json",
        }, method="POST",
    )
    try:
        opener = urllib.request.build_opener(_NoRedirect())
        with opener.open(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RuntimeError("provider_request_failed") from exc
    try:
        output = payload["choices"][0]["message"]["content"]
        if not isinstance(output, str):
            raise TypeError("Provider returned non-text content")
        usage = payload.get("usage", {})
        input_tokens = int(usage.get("prompt_tokens", max(1, len(input_text.split()))))
        output_tokens = int(usage.get("completion_tokens", max(1, len(output.split()))))
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise RuntimeError("provider_response_invalid") from exc
    return output, input_tokens, output_tokens


def _traced_provider_call(model: dict, input_text: str, system_prompt: str, data):
    adapter = model["adapter"]
    started = time.monotonic()
    outcome = "failed"
    with get_tracer(__name__).start_as_current_span("model.provider_call") as span:
        span.set_attribute("model.adapter", adapter)
        span.set_attribute("model.id", model["id"])
        span.set_attribute("model.provider_id", model["provider_id"])
        try:
            result = _provider_call(model, input_text, system_prompt, data)
            outcome = "succeeded"
            return result
        except Exception as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR, type(exc).__name__))
            raise
        finally:
            MODEL_CALLS.labels(adapter, outcome).inc()
            MODEL_DURATION.labels(adapter).observe(time.monotonic() - started)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def generate(data, owner_id: str) -> dict:
    route = repository.get_owned("model_routes", data.route_id, owner_id)
    if not route:
        raise HTTPException(404, "Model route not found")
    models = repository.get_models_for_route(owner_id, route)
    if not models:
        raise HTTPException(422, "Model route has no active, available models")
    raw_input, prompt_id, system_prompt = _render_input(data, owner_id)
    policy = get_policy(owner_id)
    try:
        if len(raw_input) + len(system_prompt) > policy["max_input_characters"]:
            raise HTTPException(413, "Input exceeds the configured character limit")
        safe_input, decisions = _apply_input_policy(raw_input, policy)
        safe_system_prompt, system_decisions = _apply_input_policy(system_prompt, policy)
        decisions.extend(system_decisions)
    except HTTPException as exc:
        repository.save_invocation({
            "id": repository.new_id(), "owner_id": owner_id, "route_id": route["id"],
            "prompt_version_id": prompt_id, "status": "blocked", "error_code": "input_policy",
        })
        raise exc

    candidates = models if route["fallback_enabled"] else models[:1]
    last_error = "provider_request_failed"
    for model in candidates:
        invocation_id = repository.new_id()
        started = time.monotonic()
        if model["adapter"] != "mock":
            record_security_event(
                action="secret.use",
                target_type="model_providers",
                actor_id=owner_id,
                tenant_id=get_current_tenant_id(),
                details={"provider_id": model["provider_id"]},
            )
        try:
            output, input_tokens, output_tokens = _traced_provider_call(
                model, safe_input, safe_system_prompt, data
            )
        except (RuntimeError, ValueError) as exc:
            elapsed = int((time.monotonic() - started) * 1000)
            last_error = str(exc) if isinstance(exc, RuntimeError) else "provider_configuration_invalid"
            repository.save_invocation({
                "id": invocation_id, "owner_id": owner_id, "route_id": route["id"],
                "provider_id": model["provider_id"], "model_id": model["id"],
                "prompt_version_id": prompt_id, "status": "failed", "latency_ms": elapsed,
                "guardrail_decisions": decisions, "error_code": last_error,
            })
            continue
        elapsed = int((time.monotonic() - started) * 1000)
        cost = (
            input_tokens * model["input_cost_per_million"]
            + output_tokens * model["output_cost_per_million"]
        ) / 1_000_000
        try:
            safe_output = _apply_output_policy(output, policy, decisions)
        except HTTPException as exc:
            repository.save_invocation({
                "id": invocation_id, "owner_id": owner_id, "route_id": route["id"],
                "provider_id": model["provider_id"], "model_id": model["id"],
                "prompt_version_id": prompt_id, "status": "blocked", "latency_ms": elapsed,
                "input_tokens": input_tokens, "output_tokens": output_tokens, "cost": cost,
                "guardrail_decisions": decisions, "error_code": "output_policy",
            })
            raise exc
        repository.save_invocation({
            "id": invocation_id, "owner_id": owner_id, "route_id": route["id"],
            "provider_id": model["provider_id"], "model_id": model["id"],
            "prompt_version_id": prompt_id, "status": "succeeded", "latency_ms": elapsed,
            "input_tokens": input_tokens, "output_tokens": output_tokens, "cost": cost,
            "guardrail_decisions": decisions,
        })
        return {
            "invocation_id": invocation_id, "model_id": model["id"], "output": safe_output,
            "input_tokens": input_tokens, "output_tokens": output_tokens, "latency_ms": elapsed,
            "cost": cost, "guardrail_decisions": decisions,
        }
    raise HTTPException(502, "All configured providers failed: " + last_error)


def list_invocations(owner_id: str) -> list[dict]:
    return repository.list_invocations(owner_id)


def run_evaluation(data, owner_id: str) -> dict:
    route = repository.get_owned("model_routes", data.route_id, owner_id)
    if not route:
        raise HTTPException(404, "Model route not found")
    if data.prompt_version_id and not repository.get_owned("prompt_versions", data.prompt_version_id, owner_id):
        raise HTTPException(404, "Prompt version not found")
    results = []
    for case in data.cases:
        response = generate(
            GenerateRequest(
                route_id=data.route_id, prompt_version_id=data.prompt_version_id,
                input=case.input, variables=case.variables, temperature=0.0, max_output_tokens=1024,
            ),
            owner_id,
        )
        predicted = response["output"].strip().casefold()
        expected = case.expected_output.strip().casefold()
        passed = predicted == expected if data.evaluation_type == "exact_match" else expected in predicted
        score = 1.0 if passed else 0.0
        repository.update_invocation_quality(response["invocation_id"], score)
        results.append({
            "passed": passed, "score": score,
            "invocation_id": response["invocation_id"], "model_id": response["model_id"],
        })
    return repository.save_evaluation(
        owner_id, data.prompt_version_id, data.route_id, data.evaluation_type, results
    )
