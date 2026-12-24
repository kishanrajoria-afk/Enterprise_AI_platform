import secrets

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from app.core.config import settings
from app.core.request_context import set_request_context
from app.core.security import decode_access_token
from app.features.auth.schemas import UserRole
from app.features.auth.repository import get_user_by_id
from app.features.auth.security_repository import validate_session
from app.features.tenants.repository import resolve_user_tenant

bearer_scheme = HTTPBearer(auto_error=False)


async def get_authenticated_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    api_key = request.headers.get("X-API-Key")
    authorization = request.headers.get("Authorization")
    if not api_key and authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() in ("api-key", "apikey", "bearer"):
            candidate = value.strip()
            if candidate.startswith("jka_"):
                api_key = candidate

    if api_key:
        from app.features.api_keys.repository import get_active_api_key

        key_record = get_active_api_key(api_key)
        if key_record is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid, revoked, or expired API key",
            )
        user = get_user_by_id(key_record["owner_user_id"])
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API key owner is inactive or unavailable",
            )
        user.api_key_scopes = key_record["scopes"]
        user.tenant_id = key_record["tenant_id"]
        user.session_id = None
        user.api_key_tenant_id = key_record["tenant_id"]
        set_request_context(actor_id=user.id)
        return user

    cookie_auth = credentials is None and bool(request.cookies.get("access_token"))
    token = credentials.credentials if credentials else request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization bearer token is required",
        )
    try:
        payload = decode_access_token(token)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        ) from exc

    user = get_user_by_id(payload.get("sub"))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User is inactive or unavailable",
        )
    session_id = payload.get("sid")
    token_tenant_id = payload.get("tenant_id")
    if session_id and (
        not token_tenant_id
        or not validate_session(session_id, user.id, token_tenant_id)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired or been revoked",
        )
    if cookie_auth and request.method.upper() not in {"GET", "HEAD", "OPTIONS"}:
        csrf_cookie = request.cookies.get("csrf_token")
        csrf_header = request.headers.get("X-CSRF-Token")
        if (
            not csrf_cookie
            or not csrf_header
            or not secrets.compare_digest(csrf_cookie, csrf_header)
        ):
            raise HTTPException(status_code=403, detail="CSRF token is missing or invalid")
        origin = request.headers.get("Origin")
        if origin and origin not in settings.cors_origins:
            raise HTTPException(status_code=403, detail="Request origin is not allowed")
    user.tenant_id = token_tenant_id
    user.session_id = session_id
    request.state.authenticated_user_id = user.id
    request.state.token_tenant_id = token_tenant_id
    set_request_context(actor_id=user.id)
    return user


async def get_current_user(
    request: Request,
    user=Depends(get_authenticated_user),
):
    api_key_tenant_id = getattr(user, "api_key_tenant_id", None)
    token_tenant_id = user.tenant_id
    requested_tenant_id = request.headers.get("X-Tenant-ID")
    bound_tenant_id = api_key_tenant_id or token_tenant_id
    if bound_tenant_id and requested_tenant_id and requested_tenant_id != bound_tenant_id:
        raise HTTPException(status_code=403, detail="Credential is bound to a different tenant")
    tenant_id = requested_tenant_id or bound_tenant_id
    membership = resolve_user_tenant(user.id, tenant_id)
    user.tenant_id = membership["id"]
    user.tenant_role = membership["role"]
    user.active_tenant_id = membership["id"]
    request.state.tenant_id = membership["id"]
    set_request_context(tenant_id=membership["id"])
    return user


def require_roles(*allowed_roles: UserRole):
    def dependency(user=Depends(get_current_user)):
        if (
            UserRole.admin in allowed_roles
            and getattr(user, "tenant_role", None) in {"owner", "admin"}
        ):
            return user
        if UserRole(user.role) not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return user

    return dependency


def require_project_role(*allowed_roles: str):
    def dependency(project_id: str, user=Depends(get_current_user)):
        from app.features.projects.repository import get_project_member_role

        role = get_project_member_role(project_id, user.id)
        if role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this project",
            )
        return user

    return dependency


def require_api_scopes(*required_scopes: str):
    def dependency(user=Depends(get_current_user)):
        granted_scopes = getattr(user, "api_key_scopes", None)
        if granted_scopes is None:
            return user
        if "*" in granted_scopes:
            return user
        missing = [scope for scope in required_scopes if scope not in granted_scopes]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="API key does not have the required scope",
            )
        return user

    return dependency
