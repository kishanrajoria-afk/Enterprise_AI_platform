# OpenShift AI vs. Sify InfinitAIZEN and CloudInfinit+AI

## Scope and comparison method

This comparison uses [featurelist.md](./featurelist.md) for the OpenShift AI 3.6
capability descriptions and Sify-authored public pages for the Sify platform. The Sify
side is treated as a platform portfolio, not just this repository: public material
describes **InfinitAIZEN** (AI/agentic execution), **CloudInfinit+AI** (AI cloud/GPU
infrastructure), and **CloudInfinit Kubernetes Service (CKS)** (managed Kubernetes).
The public sources were checked on 17 December 2026.

Sify's public material describes a Kubernetes-enabled AI platform stack: CKS provisions
and operates Kubernetes clusters, while InfinitAIZEN is described as deployable across
on-premises and cloud environments. The sources reviewed do not specify that every
InfinitAIZEN installation runs on CKS or disclose all internal implementation details.
Accordingly, the comparison distinguishes platform-level public descriptions from what
is present in the workspace code. Public claims are vendor-published descriptions, not
independently tested product behavior.

| Feature | OpenShift AI (from featurelist.md) | Sify platform (publicly described) | Comparison |
|---|---|---|---|
| Platform architecture | AI/ML platform integrated with OpenShift Container Platform and its operators, Kubernetes resources, and cluster administration. | Portfolio combines InfinitAIZEN's enterprise AI execution layer, CloudInfinit+AI's sovereign/cloud-agnostic AI infrastructure, and CKS managed Kubernetes. InfinitAIZEN is described as deployable on-premises, in cloud, or hybrid. [S1][S2][S3] | **Different but overlapping scope.** Both address enterprise AI and Kubernetes-based deployment. OpenShift AI is OCP-native; Sify describes a cloud-agnostic platform plus managed services and infrastructure. |
| Kubernetes provisioning and operations | OpenShift AI is installed and managed on OpenShift; platform components are administered through OpenShift operators and APIs. | CKS publicly lists cluster/control-plane/node provisioning, HA, scaling, upgrades, decommissioning, multi-cluster management/federation, dashboard operations, and 24x7 support. It also lists Kubernetes manifest/Helm deployment and CI/CD integration. [S3] | **Both include Kubernetes.** OpenShift AI is a platform running on OCP; Sify separately offers managed Kubernetes across private/public cloud environments. The control planes and product boundaries are not equivalent. |
| Cloud, hardware, and AI compute | Supports model-serving and training runtimes on documented OpenShift architectures and accelerator configurations; also supports certain targeted non-OpenShift Kubernetes deployments. | CloudInfinit+AI is described as sovereign hybrid/cloud-agnostic AI cloud with NVIDIA GPU-backed compute, AI data centers, and GPU services for training, inference, and data processing. Sify describes virtual, dedicated/virtualized, and exclusive GPU service options, plus VM, bare-metal, and container choices. [S2][S4] | **Both cover AI compute, differently.** OpenShift AI focuses on the software/control plane and supported cluster hardware; Sify also markets the underlying cloud, data-center, and managed GPU infrastructure. |
| Workbenches and AI development studio | Jupyter, code-server, and basic workbenches; Gen AI Studio/playground for prototyping models, RAG, MCP tools, and guardrails. | InfinitAIZEN pages describe a limited-access platform for building agents and workflow automation, AI studios for GenAI assistants/AIOps, and low-code declarative-SQL AI pipelines. Public pages do not specify Jupyter or code-server equivalents. [S1][S2] | **Both describe development experiences.** OpenShift publicly details workbench IDEs; Sify describes agent/AI studios and low-code development, with less public detail on IDE/workbench features. |
| Data ingestion and data engineering | Project connections, S3-compatible storage, data connectivity, Feast feature store, and Spark/distributed data processing. | InfinitAIZEN describes ingesting and transforming real-time operational/contextual data, including unstructured data, into features for predictions; it also describes integration with enterprise systems and existing data sources. [S1] | **Overlap, with different disclosed detail.** Sify describes operational-data ingestion and integration; OpenShift's source gives more named components and explicit Feast/Spark capabilities. |
| Feature engineering and feature store | Feast feature views, materialization, online access/serving, and Spark/Ray integrations. | InfinitAIZEN public pages describe contextual features and a modern data-platform architecture, but the reviewed pages do not name a Feast-equivalent feature store or document online/offline stores. [S1] | **OpenShift has more explicit feature-store detail.** Do not assume Sify lacks a feature store; it is not specifically documented in the sources reviewed. |
| Pipelines and workflow orchestration | Argo-based AI Pipelines, visual pipeline editor, versioning, caching, schedules, run management, and APIs. | InfinitAIZEN describes orchestrating workflows that combine deterministic logic and AI judgment, with human approvals, rules/policies, identity, and audit. CloudInfinit AI material also describes AI lifecycle/pipelines; CKS describes CI/CD for Kubernetes apps. [S1][S2][S3] | **Strong functional overlap.** OpenShift emphasizes ML pipeline lifecycle and Argo/Kubeflow integration; Sify emphasizes enterprise process execution and governed automation. |
| Agents and enterprise integrations | Gen AI Studio, agent workflows, tool use, MCP Gateway, and agent observability/governance capabilities. | InfinitAIZEN is described as an enterprise agentic execution platform connected to systems such as SAP, ServiceNow, and Salesforce, operational/unstructured data, people, and third-party/in-house agents. Sify publishes examples involving invoice processing, approvals, and work-order creation. [S1][S5] | **Both target agents and tools.** Sify's public positioning is strongly oriented to multi-system business-process execution; OpenShift documents platform components such as MCP Gateway and agent development. |
| Human approval and governed execution | Runtime guardrails for model inputs, outputs, and tool traffic; agent capabilities and platform role controls. | Sify describes human approvals, policy/rule enforcement, identity and audit across systems. Public use cases describe human review for uncertain invoices and recorded approvals under the approver's identity. [S1][S5] | **Substantial stated overlap.** OpenShift's source emphasizes technical runtime safety components; Sify emphasizes accountable enterprise process execution. The breadth of each implementation needs deployment-level validation. |
| Model training and predictive AI | Kubeflow Trainer, distributed workloads, AutoML, experiment workflows, and evaluation scheduling. | InfinitAIZEN describes Foresight prediction, anomaly detection, model training and serving, and integration of predictions into operations; CloudInfinit+AI advertises GPU infrastructure optimized for model training and AI workloads. [S1][S2] | **Both publicly cover training/prediction.** OpenShift names training and AutoML components; Sify describes prediction/training outcomes and GPU capacity without equivalent public component-level detail. |
| Experiments and model lifecycle | MLflow experiments, artifacts, traces, model registries, catalogs, and pipeline tracking. | The reviewed Sify pages describe AI lifecycle management, model choice, training/serving, and integrated FinOps, but do not detail an MLflow-equivalent experiment tracker or model registry API. [S1][S2] | **OpenShift has more publicly specified lifecycle tooling.** Sify's pages describe lifecycle outcomes, not enough detail to compare experiment/registry internals. |
| Model serving and multimodal inference | KServe and optimized inference runtimes, multimodal serving, autoscaling, and serving audit logging. | Sify describes model serving through InfinitAIZEN and GPU inference capacity through CloudInfinit+AI, with deployment across on-premises/cloud/hybrid environments. The reviewed pages do not name KServe, vLLM, or multimodal serving. [S1][S2] | **Both describe model serving.** OpenShift's source provides more concrete serving runtimes; Sify additionally positions managed AI infrastructure and flexible hosting. |
| Distributed inference and batch serving | llm-d distributed inference, scheduling, KV-cache features, and batch inference. | CKS describes multi-cluster Kubernetes management and CloudInfinit+AI describes scalable GPU compute. The reviewed Sify sources do not detail LLM-specific distributed inference, KV-cache scheduling, or batch inference. [S2][S3] | **OpenShift is more explicit for LLM serving internals.** Sify's Kubernetes/GPU foundation is relevant, but does not establish equivalent inference scheduling features. |
| Model providers, routing, and AI gateway | AI Gateway / MaaS external model registration, shared authentication, routing, quotas, priorities, and usage controls. | Sify publicly describes a secure AI gateway with model routing, PII controls, and audit; InfinitAIZEN is described as letting enterprises choose models. The reviewed public pages do not specify provider adapters, routing algorithms, API schemas, or quota behavior. [S1][S4] | **Publicly described overlap.** Both include model routing/gateway concepts; OpenShift's featurelist gives more explicit MaaS/API governance detail. |
| Tenant isolation, cost, and FinOps | MaaS tenant subscriptions, authorization, prioritization, API-key management, usage logs, and showback. | CloudInfinit+AI is described as dedicated or multitenant, with GPU-as-a-Service consumption choices and integrated FinOps/cost predictability. Public descriptions do not specify per-model quota/subscription semantics. [S2][S4] | **Overlap at service and cost-management levels.** OpenShift's source details MaaS request/account controls; Sify emphasizes infrastructure tenancy and cloud FinOps. |
| RAG and knowledge bases | AutoRAG workflows and Gen AI Studio RAG prototyping. | Sify's reviewed pages describe enterprise data sources and agentic applications, but do not specifically document an AutoRAG workflow or knowledge-base retrieval product. [S1] | **OpenShift has clearer public RAG feature coverage.** Sify RAG capability is not established by the sources reviewed. |
| AI safety and security | TrustyAI/NeMo Guardrails for prompts, outputs, and tool traffic; OpenShell agent sandboxing (TP); confidential inference (TP). | Sify publicly describes a secure AI gateway, PII controls, security for AI, and guardrails against prompt injection, model inversion, and data poisoning. CKS describes RBAC, network segmentation, policy management, audits, and security/compliance. [S3][S4] | **Both describe safety/security.** OpenShift lists specific components and maturity tiers; Sify's public pages state control areas but provide less technical implementation/maturity detail. |
| Evaluation and red-teaming | EvalHub/gallery benchmarks, run comparisons, MLflow integration, and scheduled red-team tests. | The reviewed Sify product pages do not detail a benchmark gallery, standard model-evaluation suite, or scheduled red-team capability. | **OpenShift has more explicit evaluation tooling in the reviewed sources.** This is a public-documentation comparison, not proof Sify has no such capability. |
| Observability and operations | Prometheus, Loki, Tempo, Perses, OpenTelemetry, inference dashboards, and agent observability; correlated observability is TP. | CKS publicly describes cluster/application monitoring and real-time metrics. InfinitAIZEN/CloudInfinit materials describe integrated FinOps, AI-led operations, and predictive/AIOps capabilities. The reviewed pages do not specify an OpenTelemetry-based AI observability stack. [S2][S3][S4] | **Both address operations.** OpenShift details telemetry components; Sify combines managed operations and FinOps with platform monitoring, with less public detail on AI request traces. |
| Multi-cloud, sovereignty, and disconnected deployment | OpenShift connected/disconnected deployment; air-gapped installation and restricted-network workflows; TP multicluster inference. | Sify describes sovereign AI, hybrid/cloud-agnostic deployment, on-premises options, and dedicated or multitenant services. Sify also publishes an agentic-AI-with-no-external-connection use-case title; the page text reviewed does not disclose its technical air-gap design. [S1][S2][S4][S5] | **Both address deployment choice and sovereignty.** OpenShift documents disconnected installation procedures; Sify positions sovereign/on-prem/cloud deployment and managed options. |
| Kubernetes application lifecycle | OpenShift manages AI platform components and Kubernetes workloads through the OCP ecosystem. | CKS publicly lists Kubernetes app catalogs, Helm/manifests, private container registry, CI/CD, scaling/upgrades, cluster federation, monitoring, DR, and managed support. [S3] | **Both have Kubernetes lifecycle capabilities.** CKS is Sify's managed Kubernetes service; OpenShift is the underlying platform ecosystem for OpenShift AI. |
| Marketplace and vertical solutions | Curated model catalogs and AI quickstarts/starter kits; platform examples and tutorials. | Sify describes prebuilt verticalized blueprints, an AI Marketplace for government/BFSI/healthcare, and industry use cases across finance, manufacturing, healthcare, education, and government. [S1][S2][S4] | **Both provide reusable starting points.** Sify emphasizes business/industry blueprints; OpenShift's source emphasizes model catalogs, quickstarts, and platform learning paths. |
| Managed services and support | Operator-managed software platform, with cluster/operator lifecycle responsibilities depending on deployment. | Sify publicly offers managed cloud/Kubernetes operations, 24x7 CKS support, migration/consulting, and managed AI/cloud infrastructure. [S2][S3] | **Sify's public portfolio includes a broader managed-service layer.** This is a service-model distinction, not a feature-level software comparison. |

## What this repository implements

The workspace is evidence for one code snapshot within the Sify application/platform
context; it should not be used to erase publicly described Sify infrastructure or
managed services. Conversely, public product descriptions should not be treated as proof
that each feature is implemented in this repository.

| Area | Evidence in this workspace | Code-level comparison |
|---|---|---|
| Projects and identity | Project memberships/roles, JWT authentication, API keys, and API scopes. | Application-level project access exists; the repository does not implement the CKS cluster identity/control plane. |
| Kubernetes/cloud infrastructure | No Kubernetes manifests, Helm charts, cluster provisioning code, or GPU orchestration were found in this workspace. | CKS and CloudInfinit+AI are public Sify services but are not implemented by this application repository. |
| Workflows and agents | Custom durable workflow engine with versioning, retries, scheduling, cancellation, resume, approvals, allowlisted tools, memory, budgets, logs, traces, and artifacts. | Substantive workflow/agent foundations; not evidence of all InfinitAIZEN production integrations or infrastructure. |
| Data and enterprise integrations | Datasource, datasink, dataset, feature-store, knowledge-base, and registry routes exist, but most are generic domain-resource CRUD. | Domain scaffolding is present; do not count it as a working connector, Feast store, data pipeline, or enterprise-system integration. |
| Models and governance | Provider/model/prompt versions, encrypted provider credentials, priority/lowest-cost routes, fallback, OpenAI-compatible generation, PII/keyword guardrails, basic evaluations, and usage/cost/latency/quality telemetry. | Meaningful app-level model governance; no model training/hosting infrastructure, feature-complete AI gateway, full evaluation suite, or broad compliance system is evidenced. |
| Observability and audit | Workflow logs/traces/artifacts and model invocation records; metrics/audit-log domains also exist as generic CRUD. | App-level execution/usage telemetry exists; integrated Prometheus/Loki/Tempo/OpenTelemetry and automatic enterprise audit across external systems are not evidenced. |
| Frontend | React UI connected to backend resources with authentication and server-state queries; several specialized visual areas remain local/demo-oriented. | The code provides a platform UI, but public feature descriptions alone do not establish completeness of its frontend workflows. |

## Summary

The earlier statement that Sify is only an application/API platform was incorrect. Sify's
public platform portfolio includes InfinitAIZEN for enterprise AI/agentic execution,
CloudInfinit+AI for sovereign AI/GPU cloud, and CKS for managed Kubernetes. That makes
Kubernetes, AI infrastructure, multi-cloud deployment, and managed operations part of
the Sify comparison—not just the workspace's API features.

At a product level, OpenShift AI is OCP-native and publishes a detailed set of AI/ML
components, including workbenches, Feast/Spark, Argo pipelines, MLflow, model serving,
llm-d, EvalHub, and observability integrations. Sify publicly positions a broader
cloud-agnostic, service-backed stack combining managed Kubernetes/GPU infrastructure
with business-oriented agent execution, workflow governance, forecasting, and enterprise
integrations. Public sources provide fewer component-level details for some areas, so
those are marked **not specified in reviewed sources**, not assumed absent.

The repository is one implementation layer, not the entire Sify portfolio: it contains
auth/project controls, workflow/agent execution, model routing/governance, and domain
APIs, while CKS/cloud provisioning, GPU management, training, and external enterprise
connectors are not present in the code snapshot reviewed.

## Sources

### OpenShift AI

- [OpenShift AI feature catalog supplied in this workspace](./featurelist.md)

### Sify official public sources

- [S1 — InfinitAIZEN](https://www.sifytechnologies.com/digital-services/infinitai/) — agentic execution platform, enterprise integrations, governed workflows, prediction, model training/serving, low-code SQL/AI pipeline descriptions, and deployment options.
- [S2 — CloudInfinit+AI services](https://www.sifytechnologies.com/cloud-services/sify-cloudinfinit-ai-services/) — sovereign/cloud-agnostic AI cloud, GPU services, AI workloads, and platform services.
- [S3 — CloudInfinit Kubernetes Service](https://www.sifytechnologies.com/kubernetes-as-a-service/) — Kubernetes provisioning, lifecycle operations, multi-cluster management, Helm/manifests, CI/CD, registry, monitoring, DR, and support.
- [S4 — Sify: Your AI. Your choices. Your move.](https://www.sifytechnologies.com/your-move/) — Sovereign AI foundation, InfinitAIZEN, AI gateway, PII controls, AI marketplace, infrastructure, and managed-service positioning.
- [S5 — Sify AI use cases](https://www.sifytechnologies.com/insights/use-cases/) — published examples for prediction-to-work-order, invoice processing with human review, approvals, private AI, and other workflows.

Public sources are statements by Sify and are cited as **publicly described** capabilities.
They do not independently verify implementation details, service availability, or
equivalence with OpenShift AI components.

## Workspace evidence

- [Backend domain routes and services](./backend/app/features/)
- [Workflow and agent execution API](./backend/app/features/executions/routes.py)
- [Model governance API](./backend/app/features/model_governance/routes.py)
- [Generic domain resource schema](./backend/app/features/domain_base.py)
- [Domain CRUD integration coverage](./backend/tests/integration/test_separated_domains.py)
- [Workflow execution integration coverage](./backend/tests/integration/test_execution_runtime.py)
- [Model governance integration coverage](./backend/tests/integration/test_model_governance.py)
