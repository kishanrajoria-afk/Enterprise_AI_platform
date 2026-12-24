Red Hat OpenShift AI Features
Red Hat OpenShift AI 3.6: Complete Features and Functions Reference
Red Hat OpenShift AI 3.6 is an enterprise AI/ML and agentic application platform built on OpenShift Container Platform, spanning data engineering, workbench-based development, MLOps pipelines, distributed training, high-throughput LLM serving, and governed multi-cluster AI agent execution. Based on the official Red Hat OpenShift AI 3.6 documentation portal and Red Hat's December 2026 announcement blogs, the 3.6 release advances full inference-stack observability, Gen AI Studio, AutoML, AutoRAG, runtime guardrails, and batch inference through llm-d to general availability (GA), alongside a GA MCP Gateway and external model registration reported in third-party coverage of the December 8, 2026 announcement. Capabilities introduced in Technology Preview (TP) include OpenShell agent sandboxing, multicluster inference, Korrel8r-based signal correlation, and confidential inference.
docs.redhat.com
+ 4

Because the full line-by-line HTML of the 3.6 release notes sub-page and the finalized 3.6 supported-configurations knowledge-base matrix were not directly accessible during review, this catalog combines the complete table of contents of the 3.6 documentation portal with Red Hat's official December 2026 blogs, 3.6 Early Access release note excerpts, and third-party coverage of the December 2026 announcement. Any component versions or OpenShift compatibility ranges drawn from the preceding 3.4/3.5 supported-configurations baseline rather than finalized 3.6 tables are explicitly labeled as such.
docs.redhat.com
+ 10

Platform Overview, Deployment Variants, and Support Tiers
The Red Hat OpenShift AI 3.6 documentation portal organizes platform capabilities across seven top-level functional sections—What's New, Discover, Get Started, Install, Configure, Administer, and Develop—plus additional cross-cutting task workflows for model serving, evaluation, safety, observability, and agent governance. Historical version options listed alongside 3.6 on the portal are 3.5, 3.4, 3.3, 3.2, and 2.25.
docs.redhat.com

The documentation defines four deployment environments for OpenShift AI 3.6, while not enumerating a separate managed cloud-service SKU within the 3.6 portal overview itself:
docs.redhat.com

Deployment Variant

Architectural Scope & Capabilities

Self-Managed / Connected Clusters

Standard installation via the Red Hat OpenShift AI Operator on an internet-connected OpenShift Container Platform cluster (CLI or web console), with selectable update channels and modular component management.
docs.redhat.com

Disconnected / Restricted Environments (Air-Gapped)

Offline installation using mirrored private registries, offline workbench images, mirrored OpenShell Helm charts, offline artifact preparation, and restricted-network OpenShell gateway deployment.
docs.redhat.com

Multimodal Model Serving Deployments

Specialized serving deployments powered by vLLM-Omni for handling multimodal inference requests across tested model configurations.
docs.redhat.com

Non-OpenShift Kubernetes Clusters

Targeted module deployment—specifically Models-as-a-Service (MaaS) and Distributed Inference with llm-d (on AWS EKS, Azure AKS, or CoreWeave Kubernetes Service)—on managed or standard Kubernetes environments.
docs.redhat.com
+ 1


Release Maturity and Support-Tier Mapping
In the 3.6 documentation table of contents, individual platform domains frequently contain sub-features spanning multiple support tiers simultaneously—for instance, AI Safety, Distributed inference with llm-d, Gen AI Studio, and Models-as-a-Service appear in more than one release-notes bucket. The table below maps the verified release status of major 3.6 capabilities:
docs.redhat.com
+ 1

Support Tier

Documented Feature Areas & Capabilities in 3.6

Generally Available (GA) (Red Hat Dec 2026 blogs & announcement coverage)

Full Inference-Stack Observability (Prometheus, Loki, Tempo, Perses, OpenTelemetry tracing, 12 llm-d dashboard panels, MLflow agent observability); Gen AI Studio, AutoRAG, and AutoML; Batch Inference through llm-d (OpenAI-compatible APIs, priority-aware scheduling); Runtime Guardrails (prompts, outputs, tool traffic); MCP Gateway & MCP Lifecycle Management, External Model Registration, and Scheduled Red-Team Testing (per third-party coverage of the Dec 8, 2026 announcement).
redhat.com
+ 3

New / Enhanced Areas in 3.6 TOC (exact per-sub-feature tier resides in full release notes)

AI Core Dashboard, AI Core Platform, DataScienceCluster API v3, AI Hub, AI Pipelines, AI Safety, AutoML, AutoRAG, Distributed Inference with llm-d, Feature Store, Gen AI Studio, IBM Z, Kubeflow Trainer, Models-as-a-Service, Observability, Model Serving, Serving Orchestration, TLS, and Workbench images.
docs.redhat.com
+ 1

Technology Preview (TP) (not recommended for production reliance)

OpenShell (agent execution sandbox); Multicluster Inference (regional residency, fail-closed routing); Correlated Observability via Korrel8r; Confidential Inference (per third-party announcement coverage; also referenced as confidential model serving in 3.6 EA2); Agent Ops, Data Registry API & Dashboard, KubeRay, and Distributed Workloads, plus TP sub-features within AI Core Platform, AI Hub, AI Safety, AutoRAG, llm-d, Gen AI Studio, MaaS, and Model Serving.
redhat.com
+ 5

Developer Preview (DP)

Sub-features under Gen AI Studio, Distributed inference with llm-d, OGX, Serving Orchestration, and Workbenches.
docs.redhat.com
+ 1

Support Removals & Deprecations

Items documented across AI Core Platform, AI Safety (migration from FMS Guardrails to NeMo Guardrails; standalone LM-Eval marked deprecated in the 3.5 baseline), Distributed inference with llm-d, Red Hat AI Inference, Workbench images, and Workbench image lifecycle stages and deprecation timeline. (Kubeflow Training Operator v1 was already deprecated in the 3.4/3.5 matrix in favor of Kubeflow Trainer v2.)
docs.redhat.com
+ 3

Known Issues Areas

Tracked in 3.6 for AI Gateway, AI Hub, AI Safety, AutoRAG, Distributed inference with llm-d, Lifecycle Operator, Models-as-a-Service, and Model serving.
docs.redhat.com
+ 1


Data Science Development, Workbenches, and Data Engineering
OpenShift AI 3.6 provides integrated browser-based development environments, project-scoped storage and connection management, and scalable feature and data-processing engines designed to move teams from raw data to reproducible experiments.
docs.redhat.com

Capability Area

Features and Functions Offered

Projects & Connections

Create and manage data science projects; configure cluster storage and custom PVC sizes; configure storage classes; manage reusable project connection types; connect to S3-compatible object storage (manage buckets and files).
docs.redhat.com

Workbenches & IDEs

Create, manage, stop, and troubleshoot Jupyter notebook workbenches, code-server workbenches, and basic workbenches. Includes Git collaboration, Python package management, and disconnected-environment workbench images.
docs.redhat.com

Feature Store (Feast)

Define machine learning features and create feature views; retrieve features for model training; configure data stores; connect Feature Store to workbenches; configure Ray and Spark (SparkApplication batch engine) compute engines; enable OpenID Connect (OIDC) authentication; tune performance and optimize serving/access; configure HA and autoscaling; production deployment and dedicated CLI reference.
docs.redhat.com

Distributed Data Processing

Kubeflow Spark Operator for Kubernetes-native Spark workloads (activation, architecture, custom-namespace execution) and offloading Feature Store batch materialization to Spark clusters.
docs.redhat.com

Data Discovery & Connectivity

Data Registry (API and dashboard UI in Technology Preview) acting as a searchable index for humans and AI agents; Data Connect Hub (referenced in 3.6 EA2 notes and Red Hat's December 2026 blog for centralized enterprise data connectivity, though EA2 notes it lacks a dashboard UI, runs as a single shared cluster instance, and does not support cross-namespace credential references or write access to data sources).
docs.redhat.com
+ 3

Guided Learning & Quickstarts

Built-in end-to-end tutorials covering Fraud Detection (predictive AI, automated pipelines, distributed training, feature store) and Hospital Helpdesk (Gen AI, observability/tracing, RAG, tools and agents), plus AI Quickstarts, Agentic Starter Kits, and the AI267LS course reference.
docs.redhat.com
+ 1


MLOps, Pipelines, Experiment Tracking, and Distributed Training
Beyond interactive notebooks, 3.6 delivers lifecycle automation across pipeline orchestration, experiment and trace management, model registries, and queue-governed distributed training.
docs.redhat.com
+ 1

Capability Area

Features and Functions Offered

AI Pipelines (Argo Workflows)

Configure pipeline servers (including bring-your-own Argo Workflows instance); define deployable pipeline structures; migrate pipelines from database to Kubernetes API storage; import pipelines to the dashboard; track pipeline version histories; control task caching; configure run storage; schedule, manage, and archive active runs; visual pipeline editor in JupyterLab (with runtime configuration and export); programmatic management of pipelines, experiments, and runs.
docs.redhat.com
+ 1

MLflow Experiment & Trace Management

Install and configure MLflow with workspace-aware artifact serving and a dedicated artifact server; track experiments and large artifact transfers via the MLflow SDK; integrate and compare experiments inside workbenches; automatic pipeline run tracking; GenAI experiments and agent trace inspection re-engineered for production scale (tens of millions of spans, according to Red Hat's blog); configure trace analytics rollups, trace archiving, and upgrade planning for existing trace data.
redhat.com
+ 2

AutoML & AutoRAG

AutoML: train candidate predictive models, review prediction metrics and run settings, launch runs from experiment notebooks, and select models for prediction. AutoRAG: automated retrieval-augmented generation workflows (3.6 EA2 notes expanded discovery, extraction, and processing for additional non-tabular sources). Both capabilities are reported as GA in 3.6.
docs.redhat.com
+ 4

Model Registries & Catalogs

Set up and manage Model Registries; control model discoverability across teams; configure and manage model catalog sources in OpenShift, including curated Red Hat-validated models ready for deployment.
docs.redhat.com
+ 1

Distributed Workloads & Training

Manage distributed workloads at scale using Kueue / Red Hat build of Kueue Operator (quota governance, workload scheduling, migration tooling, and routing of evaluation jobs alongside training and inference), KubeRay, and Kubeflow Trainer v2.
docs.redhat.com
+ 3


Model Serving, Distributed Inference, and Models-as-a-Service (MaaS)
Model serving in Red Hat OpenShift AI 3.6 combines single-model and multimodal runtimes with distributed LLM inference (llm-d) and multi-tenant, multi-cluster API governance through Models-as-a-Service (MaaS).
docs.redhat.com
+ 2

Capability Area

Features and Functions Offered

Core Serving & Multimodal Inference

KServe and Red Hat AI Inference container images (registry.redhat.io) optimized for LLMs across hardware targets (including fast-build custom ServingRuntimes); Multimodal model serving with vLLM-Omni covering prerequisite checks, deployment, inference invocation, and tested configurations; metrics-based autoscaling; serving audit logging.
access.redhat.com
+ 5

Distributed Inference with llm-d

Scheduler plugins and custom settings for LLMInferenceService; prefill-decode (P/D) disaggregation over InfiniBand and RoCE v2 (marked TP in 3.5 documentation) using NixlConnector KV cache transfer parameters; hierarchical KV cache tiering; batch inference (GA) sharing GPU pools with interactive traffic using OpenAI-compatible APIs and priority-aware scheduling; P/D rolling upgrades with revision-aware routing; graceful shutdown timeout tuning; vLLM uvicorn access logs; audit logging; diagnostic data collection.
docs.redhat.com
+ 4

Single-Cluster MaaS

Custom resources for MaaS lifecycle management; multi-tenancy (MaasTenantConfig) for isolated team sharing; subscriptions and request prioritization; authorization policies; API key lifecycle management (per-user generation, revocation by username or subscription, audit logs, bulk revocation API); embedding model registration, policy, and subscription controls; Praxis ExtProc tuning parameters; external OIDC authentication; CLI, API, and YAML management.
docs.redhat.com
+ 1

External Model Registration & AI Gateway

Register external model providers behind the same gateway as self-hosted models with shared authentication, rate limits, quota management, and per-agent/per-model/per-team token tracking. Includes dashboard management of CLI/YAML registrations and multi-provider API passthrough.
docs.redhat.com
+ 2

Multicluster MaaS & AI Grid (TP)

Enroll remote sites into an AI grid with stable model endpoints and provider-console management; onboard organizations with subscriptions and corporate IdP federation via Red Hat build of Keycloak (or local user management for organizations without corporate IdPs); custom claims configuration and broker isolation; residency-aware, fail-closed routing (drops requests rather than routing outside permitted regions if no eligible site is available); cross-cluster usage-log forwarding and metric export.
docs.redhat.com
+ 2

Showback & Cost Attribution

Monitor MaaS usage via Loki-based showback dashboards, configured usage-log pipelines, and exportable usage data for internal cost attribution.
docs.redhat.com


Generative AI, Agentic Infrastructure, Safety, and Evaluation
A centerpiece of Red Hat AI 3.6 is its three-layer control architecture for autonomous AI agents—combining execution isolation (OpenShell), tool-call governance (MCP Gateway), and model-provider translation (AI Gateway)—paired with runtime guardrails and structured evaluation.
redhat.com
+ 1

Capability Area

Features and Functions Offered

Gen AI Studio & Playground

Interactive playground to prototype and evaluate models, RAG pipelines, MCP tools, and guardrails before application build-out; export working setups as Configuration as Code for staging and production deployment. (Red Hat's December 16, 2026 blog also introduces Model Customization Studio for building task-specific small language models.)
redhat.com
+ 2

MCP Gateway & Lifecycle Management (GA)

Powered by Red Hat Connectivity Link; acts as a centralized control plane between agents and tools to authenticate callers, validate tool calls, and apply content guardrails. Manages MCP tool server registration, versioning, named ownership, deprecation, retirement dates, and gateway-side credential storage so agents never hold raw API keys or tokens.
docs.redhat.com
+ 2

OpenShell Agent Sandboxing (TP)

Kernel-enforced execution sandbox co-founded as an open-source project by NVIDIA with Red Hat joining as a founding contributor. Per third-party technical coverage, it applies seven security layers—Landlock filesystem restrictions, Seccomp syscall filtering, SELinux mandatory access control, user and network namespace isolation, OPA/Rego L4/L7 network policy, and L7 HTTP inspection via TLS interception. Includes an OpenShift driver (production pods) and Podman driver (local dev), browser-based admin dashboard, CLI client, OIDC/Keycloak integration, restricted-network/air-gapped deployment, and SPIFFE/SPIRE workload identity for sandboxes.
rpabotsworld.com
+ 2

AI Safety, TrustyAI & NeMo Guardrails

Runtime guardrails covering model inputs, outputs, and tool traffic (GA). Deploy and extend NeMo Guardrails with custom Python actions and LLM self-checks (trustyai.opendatahub.io/v1alpha1); migrate from FMS Guardrails to NeMo Guardrails; TrustyAI service data migration workflows for PVC and MariaDB storage when upgrading to 3.6.
redhat.com
+ 4

EvalHub, Evaluation Gallery & Red-Teaming

Unified evaluation interface (Evaluation Gallery inside EvalHub) offering curated, reusable benchmark collections (grounded document understanding, knowledge and reasoning, instruction/output reliability, tool use and function calling, trustworthiness, and multimodal VQA). Supports custom thresholds, pass/fail criteria, run comparison, MLflow result integration, Kueue scheduling, enhanced operational metrics (job lifecycles, queue depth, error rates, benchmark durations), Kubernetes lifecycle signals, and scheduled adversarial red-team testing with dated audit records. (Red Hat notes the gallery currently evaluates models, with agent-level evaluation planned for future releases.)
redhat.com
+ 4

Confidential Inference (TP)

Hardware-level security protections aimed at keeping model weights and user prompts encrypted end-to-end until reaching a verified compute environment (reported as TP in third-party announcement coverage; confidential model serving also appears in 3.6 EA2).
nitronedge.com
+ 1


Platform Administration, Security, Observability, and Hardware Support
According to Red Hat's December 8, 2026 observability announcement, core inference-stack observability moves from Technology Preview to General Availability in Red Hat AI 3.6. Built on the Red Hat OpenShift Cluster Observability Operator, it integrates Prometheus, Loki, Tempo, and Perses, automatically deploying and managing metrics, log, and tracing backends when configured with managementState: Managed. Every major inference component—vLLM, the llm-d scheduler, MaaS, and KServe—emits standardized OpenTelemetry metrics, logs, and distributed traces so operators can follow a single request from ingestion to token generation. Twelve new llm-d dashboard panels expose queue depth, KV cache utilization, KV cache transfer health in disaggregated deployments, error rates, time-to-first-token (TTFT), and prefill-versus-decode splits down to the individual pod and model. A dedicated Agent observability view under Observe & monitor surfaces multi-step agent workflows, tool-calling chains, evaluations, and prompts alongside cluster telemetry, while Korrel8r-based signal correlation enters Technology Preview to link alerts directly to engine logs and routing events.
redhat.com
+ 2

For day-to-day platform operations and governance, 3.6 is managed declaratively via DataScienceCluster API v3, offering customizable dashboard applications, component resource tuning, project-level resource allocation, backup procedures, custom namespaces, and operator/CLI uninstallation workflows. Access control supports enabling or disabling custom role management in the dashboard, viewing and filtering project roles, creating/editing/duplicating custom workbench roles, granting project access, and assigning roles to users. Identity and transport security span OIDC/Keycloak, SPIFFE/SPIRE workload identity for OpenShell sandboxes, and TLS configuration updates.
docs.redhat.com
+ 1

Across hardware and architecture support, the Red Hat AI 3.x ecosystem covers x86_64, ARM (aarch64), IBM Power (ppc64le), and IBM Z (s390x) across Bare Metal, Single Node OpenShift (SNO), hosted control planes, and IBM Cloud topologies. Supported accelerator families documented in the Red Hat AI Inference 3.5 baseline guide include NVIDIA data center GPUs (Turing through Blackwell, plus DGX Spark), AMD Instinct GPUs (MI210–MI355X via ROCm), Intel Gaudi (TP), Google TPUs v4/v5e/v5p/v6e (TP), IBM Spyre (including Spyre for IBM Z), AWS Neuron, and server CPUs, paired with GPU time slicing and custom hardware profiles in OpenShift AI. Because the finalized 3.6 compatibility matrix was unavailable during review, confirm exact 3.6 OpenShift Container Platform version bounds (the 3.5 baseline supported OCP 4.19.9+, 4.20, 4.21, 4.22, and 5.0) and driver pairings before upgrading.
access.redhat.com
+ 3

Key Limitations, Prerequisites, and Migration Notes
Planning a production rollout of Red Hat OpenShift AI 3.6 requires separating supported GA components from preview capabilities. Organizations can deploy full inference-stack observability, Gen AI Studio, AutoML, AutoRAG, batch inference (llm-d), runtime guardrails, and (as reported in announcement coverage) MCP Gateway, external model registration, and scheduled red-team testing as GA functionality. Conversely, OpenShell, multicluster inference, confidential inference, and Korrel8r correlated observability remain Technology Preview and should be evaluated in non-production clusters rather than relied upon for critical SLAs.
redhat.com
+ 3

Several hard platform prerequisites apply. Production deployment of the full platform (including OpenShell's OpenShift driver) requires OpenShift Container Platform. MCP server lifecycle governance requires Red Hat Connectivity Link, managed observability requires the OpenShift Cluster Observability Operator, and federated multicluster or sandbox identity requires Red Hat build of Keycloak (plus SPIRE when enabling SPIFFE workload identity). In multicluster deployments, residency-aware routing fails closed—dropping requests rather than routing them outside permitted regions—which protects sovereignty requirements but means a regional outage impacts affected users unless redundant capacity is provisioned within permitted boundaries.
rpabotsworld.com
+ 4

Teams upgrading from earlier 3.x releases must plan for TrustyAI service data migration (verifying PVC storage status or migrating MariaDB storage), migrating from deprecated FMS Guardrails to NeMo Guardrails, moving AI Pipelines from database storage to Kubernetes API storage, and migrating workload queuing to the Red Hat build of Kueue Operator. Early Access and announcement notes also highlight specific scope limits: Data Connect Hub in 3.6 EA2 lacked a dashboard UI, operated as a single shared cluster instance, and did not support cross-namespace credential references or write access to data sources; Evaluation Gallery covers model evaluation in 3.6, with agent-level evaluation planned for future releases. Finally, verify exact component minor versions, known issues, CVE fixes, and OCP compatibility directly in Red Hat's 3.6 release notes portal before booking a production change window.