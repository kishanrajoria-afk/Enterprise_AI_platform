from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_current_user, require_api_scopes
from app.features.model_governance import service
from app.features.model_governance.schemas import (
    EvaluationRequest,
    EvaluationResponse,
    CredentialUpdate,
    GenerateRequest,
    GenerateResponse,
    InvocationResponse,
    ModelCreate,
    ModelResponse,
    PolicyResponse,
    PolicyUpdate,
    PromptCreate,
    PromptResponse,
    ProviderCreate,
    ProviderResponse,
    RouteCreate,
    RouteResponse,
)

router = APIRouter(prefix="/model-governance", tags=["AI and model governance"])


@router.post("/providers", response_model=ProviderResponse, status_code=status.HTTP_201_CREATED)
def create_provider(data: ProviderCreate, user=Depends(get_current_user), scope=Depends(require_api_scopes("models:write"))):
    return service.create_provider(data, user.id)


@router.get("/providers", response_model=list[ProviderResponse])
def list_providers(user=Depends(get_current_user), scope=Depends(require_api_scopes("models:read"))):
    return service.list_providers(user.id)


@router.put("/providers/{provider_id}/credential", response_model=ProviderResponse)
def rotate_provider_credential(
    provider_id: str,
    data: CredentialUpdate,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("models:write")),
):
    return service.rotate_provider_credential(provider_id, data.credential, user.id)


@router.post("/models", response_model=ModelResponse, status_code=status.HTTP_201_CREATED)
def create_model(data: ModelCreate, user=Depends(get_current_user), scope=Depends(require_api_scopes("models:write"))):
    return service.create_model(data, user.id)


@router.get("/models", response_model=list[ModelResponse])
def list_models(user=Depends(get_current_user), scope=Depends(require_api_scopes("models:read"))):
    return service.list_models(user.id)


@router.post("/prompts", response_model=PromptResponse, status_code=status.HTTP_201_CREATED)
def create_prompt(data: PromptCreate, user=Depends(get_current_user), scope=Depends(require_api_scopes("models:write"))):
    return service.create_prompt(data, user.id)


@router.get("/prompts", response_model=list[PromptResponse])
def list_prompts(user=Depends(get_current_user), scope=Depends(require_api_scopes("models:read"))):
    return service.list_prompts(user.id)


@router.post("/routes", response_model=RouteResponse, status_code=status.HTTP_201_CREATED)
def create_route(data: RouteCreate, user=Depends(get_current_user), scope=Depends(require_api_scopes("models:write"))):
    return service.create_route(data, user.id)


@router.get("/routes", response_model=list[RouteResponse])
def list_routes(user=Depends(get_current_user), scope=Depends(require_api_scopes("models:read"))):
    return service.list_routes(user.id)


@router.get("/policy", response_model=PolicyResponse)
def get_policy(user=Depends(get_current_user), scope=Depends(require_api_scopes("models:read"))):
    return service.get_policy(user.id)


@router.post("/credentials/rotate-encryption-key")
def rotate_tenant_encryption_key(
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("models:write")),
):
    if user.tenant_role not in {"owner", "admin"}:
        raise HTTPException(status_code=403, detail="Tenant administrator access is required")
    return service.rotate_tenant_encryption_key(user.id)


@router.put("/policy", response_model=PolicyResponse)
def put_policy(data: PolicyUpdate, user=Depends(get_current_user), scope=Depends(require_api_scopes("models:write"))):
    return service.put_policy(data, user.id)


@router.post("/generate", response_model=GenerateResponse)
def generate(data: GenerateRequest, user=Depends(get_current_user), scope=Depends(require_api_scopes("models:execute"))):
    return service.generate(data, user.id)


@router.get("/invocations", response_model=list[InvocationResponse])
def list_invocations(user=Depends(get_current_user), scope=Depends(require_api_scopes("models:read"))):
    return service.list_invocations(user.id)


@router.post("/evaluations", response_model=EvaluationResponse, status_code=status.HTTP_201_CREATED)
def run_evaluation(data: EvaluationRequest, user=Depends(get_current_user), scope=Depends(require_api_scopes("models:evaluate"))):
    return service.run_evaluation(data, user.id)
