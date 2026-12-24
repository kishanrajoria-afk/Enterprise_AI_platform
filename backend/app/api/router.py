from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.features.auth.routes import router as auth_router
from app.features.projects.routes import router as projects_router
from app.features.api_keys.routes import router as api_keys_router
from app.features.agents.routes import router as agents_router
from app.features.llm_configurations.routes import router as llm_configurations_router
from app.features.workflows.routes import router as workflows_router
from app.features.knowledge_bases.routes import router as knowledge_bases_router
from app.features.data_integration.routes import router as data_integration_router
from app.features.datasets_feature_stores.routes import router as datasets_feature_stores_router
from app.features.experiments_models.routes import router as experiments_models_router
from app.features.deployments_servings.routes import router as deployments_servings_router
from app.features.registries.routes import router as registries_router
from app.features.identity_functions.routes import router as identity_functions_router
from app.features.notifications.routes import router as notifications_router
from app.features.audit_logs.routes import router as audit_logs_router
from app.features.metrics.routes import router as metrics_router
from app.features.executions.routes import router as executions_router
from app.features.model_governance.routes import router as model_governance_router
from app.features.storage.routes import router as storage_router
from app.features.tenants.routes import router as tenants_router
from app.features.webhooks.routes import router as webhooks_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(projects_router)
api_router.include_router(auth_router)
api_router.include_router(api_keys_router)
api_router.include_router(agents_router)
api_router.include_router(llm_configurations_router)
api_router.include_router(workflows_router)
api_router.include_router(knowledge_bases_router)
api_router.include_router(data_integration_router)
api_router.include_router(datasets_feature_stores_router)
api_router.include_router(experiments_models_router)
api_router.include_router(deployments_servings_router)
api_router.include_router(registries_router)
api_router.include_router(identity_functions_router)
api_router.include_router(notifications_router)
api_router.include_router(audit_logs_router)
api_router.include_router(metrics_router)
api_router.include_router(executions_router)
api_router.include_router(model_governance_router)
api_router.include_router(storage_router)
api_router.include_router(tenants_router)
api_router.include_router(webhooks_router)
