import hashlib
import hmac
import ipaddress
import json
import logging
import secrets
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from fastapi import HTTPException

from app.core.audit import record_security_event
from app.core.config import settings
from app.core.request_context import get_current_tenant_id
from app.features.model_governance.crypto import decrypt_credential, encrypt_credential
from app.features.webhooks import repository
from app.features.webhooks.schemas import WEBHOOK_EVENTS, WebhookCreate

logger = logging.getLogger(__name__)


def _validate_target(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.port not in (None, 443)
    ):
        raise HTTPException(status_code=422, detail="Webhook URL must be a plain HTTPS endpoint on port 443")
    host = parsed.hostname.rstrip(".").lower()
    allowed = {item.rstrip(".").lower() for item in settings.webhook_allowed_hosts}
    if host not in allowed:
        raise HTTPException(status_code=422, detail="Webhook host is not allowlisted")
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise HTTPException(status_code=422, detail="Webhook host could not be resolved") from exc
    if not addresses or any(
        not ipaddress.ip_address(item[4][0]).is_global for item in addresses
    ):
        raise HTTPException(status_code=422, detail="Webhook host must resolve only to public IP addresses")
    return urllib.parse.urlunsplit(("https", parsed.netloc, parsed.path or "/", "", ""))


def _response(row: dict, secret: str | None = None) -> dict:
    return {
        "id": row["id"],
        "url": row["url"],
        "event_types": json.loads(row["event_types_json"]),
        "is_active": bool(row["is_active"]),
        "created_at": row["created_at"],
        "signing_secret": secret,
    }


def create_webhook(data: WebhookCreate, owner_id: str) -> dict:
    unknown_events = set(data.event_types) - set(WEBHOOK_EVENTS)
    if unknown_events:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported webhook events: {', '.join(sorted(unknown_events))}",
        )
    url = _validate_target(str(data.url))
    secret = secrets.token_urlsafe(32)
    row = repository.create_webhook(
        owner_id, url, encrypt_credential(secret), sorted(set(data.event_types))
    )
    return _response(row, secret)


def list_webhooks(owner_id: str) -> list[dict]:
    return [_response(row) for row in repository.list_webhooks(owner_id)]


def rotate_webhook_secret(webhook_id: str, owner_id: str) -> dict:
    row = repository.get_webhook(webhook_id, owner_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Webhook not found")
    secret = secrets.token_urlsafe(32)
    if not repository.rotate_secret(webhook_id, owner_id, encrypt_credential(secret)):
        raise HTTPException(status_code=404, detail="Webhook not found")
    record_security_event(
        action="secret.rotate",
        target_type="webhook_endpoints",
        actor_id=owner_id,
        tenant_id=get_current_tenant_id(),
        details={"webhook_id": webhook_id},
    )
    return {"id": webhook_id, "signing_secret": secret}


def delete_webhook(webhook_id: str, owner_id: str) -> None:
    if not repository.delete_webhook(webhook_id, owner_id):
        raise HTTPException(status_code=404, detail="Webhook not found")


def signature(secret: str, timestamp: str, body: bytes) -> str:
    signed_payload = timestamp.encode("ascii") + b"." + body
    digest = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def deliver_event(tenant_id: str, event_type: str, payload: dict) -> None:
    if event_type not in WEBHOOK_EVENTS:
        raise ValueError(f"Unsupported webhook event: {event_type}")
    event_id = f"evt_{uuid.uuid4().hex}"
    body = json.dumps(
        {"id": event_id, "type": event_type, "data": payload},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    for endpoint in repository.list_subscribers(tenant_id, event_type):
        try:
            record_security_event(
                action="secret.use",
                target_type="webhook_endpoints",
                actor_id=endpoint["owner_id"],
                tenant_id=tenant_id,
                details={"webhook_id": endpoint["id"], "purpose": "event_signing"},
            )
            secret = decrypt_credential(endpoint["secret_ciphertext"])
            timestamp = str(int(time.time()))
            safe_url = _validate_target(endpoint["url"])
            request = urllib.request.Request(
                safe_url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "X-JKAIVerse-Event": event_type,
                    "X-JKAIVerse-Event-ID": event_id,
                    "X-JKAIVerse-Timestamp": timestamp,
                    "X-JKAIVerse-Signature": signature(secret, timestamp, body),
                },
                method="POST",
            )
            with urllib.request.build_opener(_NoRedirect()).open(request, timeout=5) as response:
                if response.status >= 300:
                    raise urllib.error.HTTPError(
                        endpoint["url"], response.status, "Webhook delivery rejected", response.headers, None
                    )
        except (urllib.error.URLError, TimeoutError, OSError, HTTPException, ValueError) as exc:
            logger.warning(
                "Webhook delivery failed for endpoint %s (%s)",
                endpoint["id"],
                type(exc).__name__,
            )
            record_security_event(
                action="webhook.delivery_failed",
                target_type="webhook_endpoints",
                actor_id=endpoint["owner_id"],
                tenant_id=tenant_id,
                details={"webhook_id": endpoint["id"], "event_type": event_type},
            )
        else:
            record_security_event(
                action="webhook.delivered",
                target_type="webhook_endpoints",
                actor_id=endpoint["owner_id"],
                tenant_id=tenant_id,
                details={"webhook_id": endpoint["id"], "event_type": event_type},
            )
