import json
import os
from pydantic import field_validator, model_validator

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(
            ".env",
            f".env.{os.getenv('ENVIRONMENT', 'development')}",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "JKAIVerse API"
    environment: str = "development"
    database_url: str = "sqlite:///./data/jkaiverse.db"
    database_path: str = "./data/jkaiverse.db"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    jwt_secret: str = "development-only-change-this-secret"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    session_ttl_days: int = 14
    session_secret: str = "development-only-change-this-session-secret"
    session_cookie_samesite: str = "lax"
    api_key_pepper: str = "development-only-change-this-api-key-pepper"
    credential_encryption_key: str = "development-only-change-this-provider-key"
    credential_encryption_previous_keys: list[str] = []
    redis_url: str | None = None
    cache_ttl_seconds: int = 60
    rabbitmq_url: str | None = None
    worker_enabled: bool = True
    metrics_enabled: bool = True
    metrics_port: int = 8001
    otel_service_name: str = "jkaiverse-api"
    otel_exporter_otlp_endpoint: str | None = None
    object_storage_enabled: bool = False
    object_storage_endpoint: str | None = None
    object_storage_region: str = "us-east-1"
    object_storage_bucket: str | None = None
    object_storage_access_key: str | None = None
    object_storage_secret_key: str | None = None
    object_storage_max_upload_bytes: int = 25 * 1024 * 1024
    max_request_body_bytes: int = 10 * 1024 * 1024
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60
    auth_rate_limit_requests: int = 60
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_use_starttls: bool = True
    entra_tenant_id: str | None = None
    entra_client_id: str | None = None
    entra_client_secret: str | None = None
    entra_redirect_uri: str | None = None
    entra_post_logout_redirect_uri: str | None = None
    entra_success_redirect_uri: str = "http://localhost:5173/"
    webhook_allowed_hosts: list[str] = []

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                try:
                    parsed = json.loads(stripped)
                    if isinstance(parsed, list):
                        return parsed
                except json.JSONDecodeError:
                    pass
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("webhook_allowed_hosts", mode="before")
    @classmethod
    def parse_webhook_hosts(cls, value):
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return parsed
            return [item.strip().lower() for item in value.split(",") if item.strip()]
        return value

    @field_validator("credential_encryption_previous_keys", mode="before")
    @classmethod
    def parse_previous_encryption_keys(cls, value):
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                return json.loads(stripped)
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.session_cookie_samesite.lower() not in {"lax", "strict", "none"}:
            raise ValueError("SESSION_COOKIE_SAMESITE must be lax, strict, or none")
        if self.environment.lower() == "production":
            if not self.database_url.startswith("postgresql"):
                raise ValueError("Production requires a PostgreSQL DATABASE_URL")
            if self.jwt_secret.startswith("development-only"):
                raise ValueError("Production requires a secure JWT_SECRET")
            if self.api_key_pepper.startswith("development-only"):
                raise ValueError("Production requires a secure API_KEY_PEPPER")
            if self.credential_encryption_key.startswith("development-only"):
                raise ValueError("Production requires a secure CREDENTIAL_ENCRYPTION_KEY")
            if self.session_secret.startswith("development-only"):
                raise ValueError("Production requires a secure SESSION_SECRET")
            if not self.redis_url:
                raise ValueError("Production requires REDIS_URL")
            if not self.rabbitmq_url:
                raise ValueError("Production requires RABBITMQ_URL")
            if not self.object_storage_enabled or not self.object_storage_bucket:
                raise ValueError("Production requires enabled object storage and OBJECT_STORAGE_BUCKET")
        entra_values = (
            self.entra_tenant_id,
            self.entra_client_id,
            self.entra_client_secret,
            self.entra_redirect_uri,
        )
        if any(entra_values) and not all(entra_values):
            raise ValueError("Microsoft Entra OIDC settings must be configured together")
        return self


settings = Settings()
