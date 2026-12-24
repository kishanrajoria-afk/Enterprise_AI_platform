import secrets
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit
from collections.abc import Mapping

from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core import audit as audit_repository
from app.core.dependencies import get_current_user
from app.core.request_context import set_request_context
from app.core.security import create_access_token, hash_password, verify_password
from app.features.auth import security_repository
from app.features.auth.email import send_email_otp
from app.features.auth.repository import (
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_count,
)
from app.features.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.features.tenants import repository as tenant_repository

router = APIRouter(prefix="/auth", tags=["authentication"])


class LoginMfaRequest(BaseModel):
    challenge: str = Field(min_length=20, max_length=256)
    code: str = Field(pattern=r"^\d{6}$")


class MfaVerifyRequest(LoginMfaRequest):
    pass


oauth = OAuth()
if settings.entra_client_id and settings.entra_client_secret and settings.entra_redirect_uri:
    oauth.register(
        name="microsoft",
        client_id=settings.entra_client_id,
        client_secret=settings.entra_client_secret,
        server_metadata_url=(
            "https://login.microsoftonline.com/"
            f"{quote(settings.entra_tenant_id, safe='')}/v2.0/.well-known/openid-configuration"
        ),
        client_kwargs={"scope": "openid profile email"},
    )


def _set_session_cookies(
    response: Response,
    user: UserResponse,
    tenant_id: str,
    user_agent: str | None,
    set_cookies: bool = True,
    action: str = "auth.login",
) -> str:
    set_request_context(actor_id=user.id, tenant_id=tenant_id)
    session, refresh_token = security_repository.create_session(
        user.id, tenant_id, user_agent
    )
    access_token = create_access_token(
        user.id, user.role.value, session["id"], tenant_id
    )
    user.session_id = session["id"]
    user.tenant_id = tenant_id
    user.active_tenant_id = tenant_id
    secure = (
        settings.environment.lower() == "production"
        or settings.session_cookie_samesite.lower() == "none"
    )
    if set_cookies:
        response.set_cookie(
            "access_token",
            access_token,
            max_age=settings.access_token_minutes * 60,
            httponly=True,
            secure=secure,
            samesite=settings.session_cookie_samesite.lower(),
            path="/",
        )
        response.set_cookie(
            "refresh_token",
            refresh_token,
            max_age=settings.session_ttl_days * 86400,
            httponly=True,
            secure=secure,
            samesite=settings.session_cookie_samesite.lower(),
            path="/api/v1/auth",
        )
        response.set_cookie(
            "csrf_token",
            secrets.token_urlsafe(32),
            max_age=settings.session_ttl_days * 86400,
            httponly=False,
            secure=secure,
            samesite=settings.session_cookie_samesite.lower(),
            path="/",
        )
    audit_repository.record_security_event(
        action=action,
        target_type="user",
        actor_id=user.id,
        tenant_id=tenant_id,
    )
    return access_token


def _clear_session_cookies(response: Response) -> None:
    for name, path in (
        ("access_token", "/"),
        ("refresh_token", "/api/v1/auth"),
        ("csrf_token", "/"),
    ):
        response.delete_cookie(name, path=path)


def _session_response(access_token: str, user: UserResponse, cookie_mode: bool):
    if cookie_mode:
        return {"token_type": "cookie", "user": user}
    return TokenResponse(access_token=access_token, user=user)


def _require_csrf(request: Request) -> None:
    cookie = request.cookies.get("csrf_token")
    header = request.headers.get("X-CSRF-Token")
    if not cookie or not header or not secrets.compare_digest(cookie, header):
        raise HTTPException(status_code=403, detail="CSRF token is missing or invalid")
    origin = request.headers.get("Origin")
    if origin and origin not in settings.cors_origins:
        raise HTTPException(status_code=403, detail="Request origin is not allowed")


def _select_tenant(user_id: str, requested_tenant_id: str | None) -> dict:
    return tenant_repository.resolve_user_tenant(user_id, requested_tenant_id)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest):
    if get_user_by_email(data.email):
        raise HTTPException(status_code=409, detail="Email is already registered")
    role = "admin" if get_user_count() == 0 else "viewer"
    try:
        return create_user(
            data.email,
            data.name,
            hash_password(data.password),
            role,
        )
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(status_code=409, detail="Email is already registered") from exc
        raise


@router.post("/login")
def login(data: LoginRequest, request: Request, response: Response):
    row = get_user_by_email(data.email)
    if row is None or not row["is_active"] or not verify_password(
        data.password, row["password_hash"]
    ):
        audit_repository.record_security_event(
            action="auth.login_failed",
            target_type="authentication",
            actor_id=row["id"] if row else None,
            tenant_id=None,
            details={"reason": "invalid_credentials"},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    memberships = tenant_repository.list_user_tenants(row["id"])
    requested_tenant_id = request.headers.get("X-Tenant-ID")
    if not requested_tenant_id and len(memberships) > 1:
        return {
            "tenant_required": True,
            "tenants": [
                {"id": item["id"], "name": item["name"], "role": item["role"]}
                for item in memberships
            ],
        }
    tenant = _select_tenant(row["id"], requested_tenant_id)
    user = get_user_by_id(row["id"])
    if user is None:
        raise HTTPException(status_code=401, detail="User is inactive or unavailable")
    cookie_mode = request.headers.get("X-Session-Mode") == "cookie"
    if user.mfa_enabled:
        code = f"{secrets.randbelow(1_000_000):06d}"
        send_email_otp(user.email, code)
        challenge = security_repository.create_login_challenge(
            user.id,
            tenant["id"],
            code,
            "login_cookie" if cookie_mode else "login_bearer",
        )
        audit_repository.record_security_event(
            action="mfa.challenge_sent",
            target_type="login",
            actor_id=user.id,
            tenant_id=tenant["id"],
        )
        return {"mfa_required": True, "challenge": challenge}

    access_token = _set_session_cookies(
        response,
        user,
        tenant["id"],
        request.headers.get("User-Agent"),
        set_cookies=cookie_mode,
    )
    return _session_response(access_token, user, cookie_mode)


@router.post("/switch-tenant")
def switch_tenant(
    tenant_id: str,
    request: Request,
    response: Response,
    user=Depends(get_current_user),
):
    _require_csrf(request)
    if not user.session_id:
        raise HTTPException(status_code=403, detail="A browser session is required to switch tenants")
    membership = tenant_repository.get_membership(tenant_id, user.id)
    if membership is None:
        raise HTTPException(status_code=403, detail="You are not a member of this tenant")
    security_repository.revoke_session(user.session_id, user.id, user.tenant_id)
    _set_session_cookies(
        response,
        user,
        tenant_id,
        request.headers.get("User-Agent"),
        action="auth.tenant_switched",
    )
    return {"token_type": "cookie", "user": user}


@router.post("/login/mfa")
def verify_login_mfa(
    data: LoginMfaRequest,
    request: Request,
    response: Response,
):
    cookie_mode = request.headers.get("X-Session-Mode") == "cookie"
    purpose = "login_cookie" if cookie_mode else "login_bearer"
    challenge = security_repository.verify_login_challenge(data.challenge, data.code, purpose)
    if challenge is None:
        audit_repository.record_security_event(
            action="auth.mfa_failed",
            target_type="authentication",
            actor_id=None,
            tenant_id=None,
            details={"reason": "invalid_or_expired_code"},
        )
        raise HTTPException(status_code=401, detail="Invalid or expired verification code")
    user = get_user_by_id(challenge["user_id"])
    if user is None or not user.is_active or not user.mfa_enabled:
        raise HTTPException(status_code=401, detail="Invalid or expired verification code")
    membership = tenant_repository.get_membership(
        challenge["tenant_id"], user.id
    )
    if membership is None:
        raise HTTPException(status_code=401, detail="Invalid or expired verification code")
    access_token = _set_session_cookies(
        response,
        user,
        membership["tenant_id"],
        request.headers.get("User-Agent"),
        set_cookies=cookie_mode,
        action="auth.login_mfa",
    )
    return _session_response(access_token, user, cookie_mode)


@router.post("/refresh")
def refresh(request: Request, response: Response):
    _require_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh session is unavailable")
    rotated = security_repository.rotate_refresh_token(refresh_token)
    if rotated is None:
        _clear_session_cookies(response)
        raise HTTPException(status_code=401, detail="Refresh session is invalid or expired")
    session, next_refresh_token = rotated
    user = get_user_by_id(session["user_id"])
    if user is None or not user.is_active or not tenant_repository.get_membership(
        session["tenant_id"], session["user_id"]
    ):
        security_repository.revoke_session(
            session["id"], session["user_id"], session["tenant_id"]
        )
        _clear_session_cookies(response)
        raise HTTPException(status_code=401, detail="Refresh session is invalid or expired")
    access_token = create_access_token(
        user.id, user.role.value, session["id"], session["tenant_id"]
    )
    set_request_context(actor_id=user.id, tenant_id=session["tenant_id"])
    audit_repository.record_security_event(
        action="auth.session_refreshed",
        target_type="user_sessions",
        actor_id=user.id,
        tenant_id=session["tenant_id"],
        details={"session_id": session["id"]},
    )
    secure = (
        settings.environment.lower() == "production"
        or settings.session_cookie_samesite.lower() == "none"
    )
    response.set_cookie(
        "access_token",
        access_token,
        max_age=settings.access_token_minutes * 60,
        httponly=True,
        secure=secure,
        samesite=settings.session_cookie_samesite.lower(),
        path="/",
    )
    response.set_cookie(
        "refresh_token",
        next_refresh_token,
        max_age=settings.session_ttl_days * 86400,
        httponly=True,
        secure=secure,
        samesite=settings.session_cookie_samesite.lower(),
        path="/api/v1/auth",
    )
    return {"token_type": "cookie", "user": user}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, user=Depends(get_current_user)):
    if user.session_id:
        security_repository.revoke_session(
            user.session_id, user.id, user.tenant_id
        )
        audit_repository.record_security_event(
            action="auth.logout",
            target_type="user_sessions",
            actor_id=user.id,
            tenant_id=user.tenant_id,
            details={"session_id": user.session_id},
        )
    _clear_session_cookies(response)


@router.get("/sessions")
def list_my_sessions(user=Depends(get_current_user)):
    return security_repository.list_sessions(user.id, user.tenant_id)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_my_session(
    session_id: str,
    response: Response,
    user=Depends(get_current_user),
):
    if not security_repository.revoke_session(session_id, user.id, user.tenant_id):
        raise HTTPException(status_code=404, detail="Session not found")
    audit_repository.record_security_event(
        action="auth.session_revoked",
        target_type="user_sessions",
        actor_id=user.id,
        tenant_id=user.tenant_id,
        details={"session_id": session_id},
    )
    if session_id == user.session_id:
        _clear_session_cookies(response)


@router.post("/mfa/email/challenge", status_code=status.HTTP_202_ACCEPTED)
def issue_mfa_challenge(
    user=Depends(get_current_user),
):
    purpose = "mfa_disable" if user.mfa_enabled else "mfa_enable"
    code = f"{secrets.randbelow(1_000_000):06d}"
    send_email_otp(user.email, code)
    challenge = security_repository.create_login_challenge(
        user.id, user.tenant_id, code, purpose
    )
    audit_repository.record_security_event(
        action="mfa.challenge_sent",
        target_type="user",
        actor_id=user.id,
        tenant_id=user.tenant_id,
        details={"purpose": purpose},
    )
    return {"challenge": challenge, "purpose": purpose}


@router.post("/mfa/email/verify", status_code=status.HTTP_204_NO_CONTENT)
def verify_mfa_challenge(
    data: MfaVerifyRequest,
    request: Request,
    user=Depends(get_current_user),
):
    _require_csrf(request)
    purpose = "mfa_disable" if user.mfa_enabled else "mfa_enable"
    challenge = security_repository.verify_login_challenge(
        data.challenge, data.code, purpose
    )
    if challenge is None or challenge["user_id"] != user.id:
        raise HTTPException(status_code=401, detail="Invalid or expired verification code")
    if challenge["tenant_id"] != user.tenant_id:
        raise HTTPException(status_code=403, detail="Challenge belongs to another tenant")
    security_repository.set_mfa_enabled(user.id, not user.mfa_enabled)
    audit_repository.record_security_event(
        action="mfa.enabled" if not user.mfa_enabled else "mfa.disabled",
        target_type="user",
        actor_id=user.id,
        tenant_id=user.tenant_id,
    )


@router.get("/entra/login")
async def entra_login(request: Request):
    if not settings.entra_client_id or not settings.entra_redirect_uri:
        raise HTTPException(status_code=503, detail="Microsoft Entra sign-in is not configured")
    return await oauth.microsoft.authorize_redirect(request, settings.entra_redirect_uri)


@router.get("/entra/callback")
async def entra_callback(request: Request):
    if not settings.entra_client_id or not settings.entra_redirect_uri:
        raise HTTPException(status_code=503, detail="Microsoft Entra sign-in is not configured")
    token = await oauth.microsoft.authorize_access_token(request)
    claims = token.get("userinfo")
    if not isinstance(claims, Mapping):
        raise HTTPException(status_code=401, detail="Microsoft identity token is invalid")
    subject = claims.get("sub")
    issuer = claims.get("iss")
    entra_tenant_id = claims.get("tid")
    email = claims.get("email") or claims.get("preferred_username")
    if not all((subject, issuer, entra_tenant_id, email)):
        raise HTTPException(status_code=401, detail="Required Microsoft identity claims are missing")

    tenant = tenant_repository.get_tenant_by_external_id(entra_tenant_id)
    if tenant is None:
        raise HTTPException(status_code=403, detail="Microsoft Entra tenant is not linked")
    user_row = security_repository.get_user_for_external_identity(issuer, subject)
    if user_row is None:
        user_row = get_user_by_email(email)
        if user_row is None or not tenant_repository.get_membership(tenant["id"], user_row["id"]):
            raise HTTPException(status_code=403, detail="User is not a member of the linked tenant")
        security_repository.link_external_identity(user_row["id"], issuer, subject)
    if not user_row["is_active"] or not tenant_repository.get_membership(
        tenant["id"], user_row["id"]
    ):
        raise HTTPException(status_code=403, detail="User is not a member of the linked tenant")
    user = get_user_by_id(user_row["id"])
    if user is None:
        raise HTTPException(status_code=401, detail="User is inactive or unavailable")
    if user.mfa_enabled:
        code = f"{secrets.randbelow(1_000_000):06d}"
        send_email_otp(user.email, code)
        challenge = security_repository.create_login_challenge(
            user.id, tenant["id"], code, "login_cookie"
        )
        audit_repository.record_security_event(
            action="mfa.challenge_sent",
            target_type="login",
            actor_id=user.id,
            tenant_id=tenant["id"],
            details={"source": "entra"},
        )
        target = urlsplit(settings.entra_success_redirect_uri)
        query = dict(parse_qsl(target.query, keep_blank_values=True))
        query["mfa_challenge"] = challenge
        response = RedirectResponse(
            urlunsplit((target.scheme, target.netloc, target.path, urlencode(query), target.fragment)),
            status_code=303,
        )
        response.set_cookie(
            "mfa_challenge",
            challenge,
            max_age=600,
            httponly=True,
            secure=(
                settings.environment.lower() == "production"
                or settings.session_cookie_samesite.lower() == "none"
            ),
            samesite=settings.session_cookie_samesite.lower(),
            path="/api/v1/auth/entra/mfa",
        )
        return response
    response = RedirectResponse(settings.entra_success_redirect_uri, status_code=303)
    _set_session_cookies(
        response,
        user,
        tenant["id"],
        request.headers.get("User-Agent"),
        action="auth.sso_login",
    )
    return response


@router.post("/entra/mfa")
def verify_entra_mfa(
    data: MfaVerifyRequest,
    request: Request,
    response: Response,
):
    challenge_token = request.cookies.get("mfa_challenge")
    if not challenge_token or not secrets.compare_digest(challenge_token, data.challenge):
        raise HTTPException(status_code=401, detail="Invalid or expired verification code")
    challenge = security_repository.verify_login_challenge(
        challenge_token, data.code, "login_cookie"
    )
    if challenge is None:
        raise HTTPException(status_code=401, detail="Invalid or expired verification code")
    user = get_user_by_id(challenge["user_id"])
    membership = tenant_repository.get_membership(
        challenge["tenant_id"], challenge["user_id"]
    )
    if user is None or not user.is_active or not user.mfa_enabled or membership is None:
        raise HTTPException(status_code=401, detail="Invalid or expired verification code")
    response.delete_cookie("mfa_challenge", path="/api/v1/auth/entra/mfa")
    _set_session_cookies(
        response,
        user,
        membership["tenant_id"],
        request.headers.get("User-Agent"),
        action="auth.sso_login",
    )
    return {"token_type": "cookie", "user": user}


@router.get("/me", response_model=UserResponse)
def get_me(user=Depends(get_current_user)):
    return user
