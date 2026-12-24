from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class ProviderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    adapter: Literal["openai_compatible", "mock"]
    base_url: str = Field(min_length=1, max_length=500)
    credential: str | None = Field(default=None, max_length=4000)


class ProviderResponse(BaseModel):
    id: str
    name: str
    adapter: str
    base_url: str
    credential_configured: bool
    credential_hint: str | None
    is_active: bool
    created_at: str


class CredentialUpdate(BaseModel):
    credential: str = Field(min_length=1, max_length=4000)


class ModelCreate(BaseModel):
    provider_id: str
    name: str = Field(min_length=1, max_length=120)
    provider_model: str = Field(min_length=1, max_length=200)
    version: str = Field(min_length=1, max_length=80)
    input_cost_per_million: float = Field(default=0, ge=0)
    output_cost_per_million: float = Field(default=0, ge=0)
    context_window: int = Field(default=8192, ge=1, le=2_000_000)


class ModelResponse(BaseModel):
    id: str
    provider_id: str
    name: str
    provider_model: str
    version: str
    input_cost_per_million: float
    output_cost_per_million: float
    context_window: int
    is_active: bool
    created_at: str


class PromptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    version: str = Field(min_length=1, max_length=80)
    system_prompt: str = Field(default="", max_length=50000)
    user_template: str = Field(min_length=1, max_length=50000)


class PromptResponse(BaseModel):
    id: str
    name: str
    version: str
    system_prompt: str
    user_template: str
    created_at: str


class RouteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    strategy: Literal["priority", "lowest_cost"] = "priority"
    model_ids: list[str] = Field(min_length=1, max_length=20)
    fallback_enabled: bool = True


class RouteResponse(BaseModel):
    id: str
    name: str
    strategy: str
    model_ids: list[str]
    fallback_enabled: bool
    created_at: str


class PolicyUpdate(BaseModel):
    pii_action: Literal["allow", "redact", "block"] = "redact"
    moderation_terms: list[str] = Field(default_factory=list, max_length=100)
    blocked_terms: list[str] = Field(default_factory=list, max_length=100)
    max_input_characters: int = Field(default=20000, ge=1, le=200000)
    max_output_characters: int = Field(default=40000, ge=1, le=200000)


class PolicyResponse(PolicyUpdate):
    updated_at: str | None = None


class GenerateRequest(BaseModel):
    route_id: str
    prompt_version_id: str | None = None
    input: str | None = Field(default=None, max_length=200000)
    variables: dict[str, Any] = Field(default_factory=dict)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_output_tokens: int = Field(default=1024, ge=1, le=32768)

    @model_validator(mode="after")
    def requires_input_or_prompt(self):
        if self.prompt_version_id is None and self.input is None:
            raise ValueError("Either input or prompt_version_id is required")
        return self


class GenerateResponse(BaseModel):
    invocation_id: str
    model_id: str
    output: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    cost: float
    guardrail_decisions: list[str]


class InvocationResponse(BaseModel):
    id: str
    route_id: str | None
    provider_id: str | None
    model_id: str | None
    prompt_version_id: str | None
    status: str
    latency_ms: int
    input_tokens: int
    output_tokens: int
    cost: float
    quality_score: float | None
    guardrail_decisions: list[str]
    error_code: str | None
    created_at: str


class EvaluationCaseInput(BaseModel):
    input: str = Field(max_length=200000)
    expected_output: str = Field(max_length=200000)
    variables: dict[str, Any] = Field(default_factory=dict)


class EvaluationRequest(BaseModel):
    route_id: str
    prompt_version_id: str | None = None
    evaluation_type: Literal["exact_match", "contains_expected"] = "exact_match"
    cases: list[EvaluationCaseInput] = Field(min_length=1, max_length=100)


class EvaluationCaseResponse(BaseModel):
    index: int
    passed: bool
    score: float


class EvaluationResponse(BaseModel):
    id: str
    evaluation_type: str
    case_count: int
    passed_count: int
    mean_score: float
    cases: list[EvaluationCaseResponse]
