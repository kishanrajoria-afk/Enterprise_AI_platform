from pydantic import BaseModel, Field, HttpUrl


WEBHOOK_EVENTS = (
    "execution.succeeded",
    "execution.failed",
    "execution.cancelled",
)


class WebhookCreate(BaseModel):
    url: HttpUrl
    event_types: list[str] = Field(min_length=1, max_length=10)


class WebhookResponse(BaseModel):
    id: str
    url: str
    event_types: list[str]
    is_active: bool
    created_at: str
    signing_secret: str | None = None


class WebhookSecretResponse(BaseModel):
    id: str
    signing_secret: str
