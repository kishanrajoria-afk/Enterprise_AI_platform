import React, {
  useState,
  useMemo,
  useCallback,
  useEffect,
  useRef,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import { authApi } from "../api/client.js";
import {
  useCreateDomainItem,
  useCreateProject,
  useDomain,
  useProjects,
} from "../api/queries.js";
import {
  Breadcrumbs,
  FavoriteToggle,
  GlobalSearch,
  NAV_SECTIONS,
  ResourceQuickAccess,
  RouteShortcut,
  useStoredList,
} from "./AppNavigation.jsx";
import { ConfirmDialog, FormField } from "./UIComponents.jsx";
import {
  Home,
  Bell,
  FolderKanban,
  Settings,
  Rocket,
  GitBranch,
  Database,
  Anchor,
  Layers,
  Table,
  FlaskConical,
  Cpu,
  Server,
  Search,
  Workflow,
  Bot,
  Sparkles,
  Plug,
  FileCode2,
  KeyRound,
  Code2,
  BookOpen,
  Activity,
  Users,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  Plus,
  Copy,
  Upload,
  Download,
  Wand2,
  ZoomIn,
  ZoomOut,
  Maximize2,
  Save,
  CheckCircle2,
  AlertTriangle,
  Info,
  SlidersHorizontal,
  ArrowRight,
  ArrowLeft,
  X,
  Menu,
  Play,
  FileText,
  ShieldCheck,
  Terminal,
  Sun,
  Moon,
  UserCheck,
  Heart,
  MessageSquare,
  Calendar,
  Clock,
  Check,
  AlertCircle,
  Filter,
} from "lucide-react";

// ============================================================================
// INITIAL SEED DATA (Derived from Observed Platform Screens)
// ============================================================================

const INITIAL_PROJECTS = [
  {
    id: "proj_health_risk",
    name: "Health_Risk_Project",
    updatedLabel: "Last updated 6 days ago",
    tags: ["AI", "DE"],
    accent: "purple",
    owner: "aizendev",
    description:
      "Wearable telemetry + clinical risk scoring pipeline and health risk workflow.",
  },
  {
    id: "proj_dipa",
    name: "dipa",
    updatedLabel: "Last updated 1 month ago",
    tags: ["DE"],
    accent: "blue",
    owner: "demo",
    description:
      "Document ingestion, parsing, indexing, and conversational knowledge base.",
  },
  {
    id: "proj_3vzl37qi7",
    name: "Manufacturing",
    updatedLabel: "Last updated 1 month ago",
    tags: ["AI", "AI", "DE"],
    accent: "purple",
    owner: "demo",
    description:
      "CAPA management, plant quality deviations, and real-time operational workflows.",
  },
  {
    id: "proj_itsm_ops",
    name: "ITSM_Ops",
    updatedLabel: "Last updated 1 month ago",
    tags: ["AI", "AI", "DE"],
    accent: "rose",
    owner: "demo",
    description:
      "ServiceNow incident triage, enrichment, and automated diagnostic context.",
  },
  {
    id: "proj_supply_chain",
    name: "SupplyChain_Logistics_Ops",
    updatedLabel: "Last updated 2 months ago",
    tags: ["AI", "AI", "DE"],
    accent: "blue",
    owner: "demo",
    description:
      "Vendor discrepancy resolution, logistics tracking, and procurement workflows.",
  },
  {
    id: "proj_bfsi",
    name: "BFSI",
    updatedLabel: "Last updated 3 weeks ago",
    tags: ["AI", "DE"],
    accent: "purple",
    owner: "demo",
    description:
      "Invoice extraction, vendor query drafting, claims adjudication, and banking flows.",
  },
  {
    id: "proj_0x1jdfh7a",
    name: "demo",
    updatedLabel: "Last updated 2 weeks ago",
    tags: ["AI"],
    accent: "blue",
    owner: "demo",
    description:
      "Sandbox environment for Forge Builder and multi-agent prototyping.",
  },
  {
    id: "proj_assist_agent",
    name: "assist_agent",
    updatedLabel: "Last updated 3 weeks ago",
    tags: ["AI", "DE"],
    accent: "purple",
    owner: "aizendev",
    description: "Assistant orchestration and copilot skill routing workspace.",
  },
];

const INITIAL_LLMS = [
  {
    id: "llm-1",
    name: "aizen_huggingface_finetuned",
    project: "Workflows",
    modelType: "llm",
    sourceType: "huggingface",
    modelName: "SumanthAizen/aizenfinetuned_networkintent_model",
    modelVersion: "-",
    endpoint: "https://hf-router.internal.aizen/networkintent",
    temperature: 0.2,
  },
  {
    id: "llm-2",
    name: "aizen_llama",
    project: "Workflows",
    modelType: "llm",
    sourceType: "aizen",
    modelName: "nit_v3_model",
    modelVersion: "1",
    endpoint: "http://107.215.217.235:8000/v1/nit_v3",
    temperature: 0.1,
  },
  {
    id: "llm-3",
    name: "hf_nit_llm",
    project: "Workflows",
    modelType: "llm",
    sourceType: "huggingface",
    modelName: "SumanthAizen/aizenfinetuned_networkintent_model",
    modelVersion: "-",
    endpoint: "https://hf-router.internal.aizen/networkintent-alt",
    temperature: 0.0,
  },
  {
    id: "llm-4",
    name: "nit_llama",
    project: "Workflows",
    modelType: "llm",
    sourceType: "aizen",
    modelName: "nit_v3_model",
    modelVersion: "1",
    endpoint: "http://107.215.217.235:8001/v1/nit_llama",
    temperature: 0.15,
  },
];

const INITIAL_AGENTS = [
  {
    id: "ag-1",
    name: "vendor_query_drafter",
    type: "content_generator",
    project: "BFSI",
    createdAt: "December 13, 2026 at 02:28 PM",
    updatedAt: "December 13, 2026 at 02:28 PM",
    modifiedToday: false,
    model: "nit_llama",
    description:
      "This agent drafts a short message to a vendor about a difference between their invoice and what was received. It receives one object field, drafting_input, and writes subject, body and cited_references as JSON, using only the values it is given. It does not decide anything.",
  },
  {
    id: "ag-2",
    name: "invoice_extractor",
    type: "content_analyzer",
    project: "BFSI",
    createdAt: "December 13, 2026 at 02:10 PM",
    updatedAt: "December 13, 2026 at 02:10 PM",
    modifiedToday: false,
    model: "aizen_llama",
    description:
      "This agent extracts information from one vendor invoice. Its input is one text field, content: the invoice as text. It returns the invoice fields as JSON, copied exactly as printed. It does not check, match, calculate or decide anything.",
  },
  {
    id: "ag-3",
    name: "servicenow_incident_extractor",
    type: "content_analyzer",
    project: "ITSM_Ops",
    createdAt: "November 24, 2026 at 11:15 AM",
    updatedAt: "November 24, 2026 at 11:15 AM",
    modifiedToday: false,
    model: "aizen_huggingface_finetuned",
    description:
      "Purpose: extract information from a ServiceNow incident. Input is one string field, content: the short description, line, then the full incident payload normalized into structured JSON.",
  },
  {
    id: "ag-4",
    name: "capa_root_cause_summarizer",
    type: "content_analyzer",
    project: "Manufacturing",
    createdAt: "November 11, 2026 at 01:45 AM",
    updatedAt: "November 11, 2026 at 01:45 AM",
    modifiedToday: false,
    model: "aizen_llama",
    description:
      "Extracts equipment fault codes, shift timestamps, and quality non-conformance parameters from plant inspection logs into structured JSON without issuing corrective actions.",
  },
  {
    id: "ag-5",
    name: "capa_action_memo_drafter",
    type: "content_generator",
    project: "Manufacturing",
    createdAt: "November 11, 2026 at 01:49 AM",
    updatedAt: "November 11, 2026 at 01:49 AM",
    modifiedToday: false,
    model: "nit_llama",
    description:
      "Drafts structured CAPA containment and investigation summaries for quality engineers using verified extraction fields and cited SOP references.",
  },
];

const INITIAL_WORKFLOWS = [
  {
    id: "wf-1",
    name: "itsm_incident_enrichment1",
    project: "ITSM_Ops",
    owner: "demo",
    dateCreated: "November 25, 2026 at 05:17 AM",
    modifiedToday: false,
    status: "Ready / Packaged",
    version: "v1.2.0",
    steps: 5,
    description:
      "Enriches incoming ITSM incidents with CMDB context, prior ticket matches, and diagnostic hints.",
  },
  {
    id: "wf-2",
    name: "itsm_incident_enrichment",
    project: "ITSM_Ops",
    owner: "demo",
    dateCreated: "November 24, 2026 at 06:12 PM",
    modifiedToday: false,
    status: "Active",
    version: "v1.0.0",
    steps: 4,
    description:
      "Baseline incident enrichment workflow parsing incident payloads and routing severity metadata.",
  },
  {
    id: "wf-3",
    name: "banking_workflow",
    project: "BFSI",
    owner: "demo",
    dateCreated: "November 12, 2026 at 05:18 AM",
    modifiedToday: false,
    status: "Active",
    version: "v1.1.0",
    steps: 6,
    description:
      "Multi-step transaction screening, anomaly enrichment, and case summary workflow.",
  },
  {
    id: "wf-4",
    name: "capa_management",
    project: "Manufacturing",
    owner: "demo",
    dateCreated: "November 11, 2026 at 01:52 AM",
    modifiedToday: false,
    status: "Active",
    version: "v1.0.3",
    steps: 7,
    description:
      "Corrective and Preventive Action workflow linking quality deviations, root-cause analysis, and approval gates.",
  },
  {
    id: "wf-5",
    name: "cashless_preauth_discharge",
    project: "BFSI",
    owner: "demo",
    dateCreated: "November 10, 2026 at 03:57 AM",
    modifiedToday: false,
    status: "Active",
    version: "v1.0.0",
    steps: 5,
    description:
      "Processes pre-authorization and discharge summary documents for policy verification.",
  },
  {
    id: "wf-6",
    name: "health_claims_adjudication",
    project: "BFSI",
    owner: "demo",
    dateCreated: "November 9, 2026 at 06:33 PM",
    modifiedToday: false,
    status: "Active",
    version: "v1.4.0",
    steps: 8,
    description:
      "Extracts claim line items, checks policy rules, and prepares adjudication packets with HITL review.",
  },
  {
    id: "wf-7",
    name: "doc_chat",
    project: "dipa",
    owner: "demo",
    dateCreated: "November 6, 2026 at 01:26 AM",
    modifiedToday: false,
    status: "Active",
    version: "v1.0.0",
    steps: 3,
    description:
      "Conversational Q&A workflow grounded over indexed documents in dipa_docs.",
  },
  {
    id: "wf-8",
    name: "doc_analyze_index",
    project: "dipa",
    owner: "demo",
    dateCreated: "November 6, 2026 at 01:10 AM",
    modifiedToday: false,
    status: "Active",
    version: "v1.0.0",
    steps: 4,
    description:
      "Analyzes parsed document sections, extracts metadata, and indexes chunks into the Knowledge Base.",
  },
  {
    id: "wf-9",
    name: "doc_parse",
    project: "dipa",
    owner: "demo",
    dateCreated: "November 6, 2026 at 01:09 AM",
    modifiedToday: false,
    status: "Active",
    version: "v1.0.0",
    steps: 2,
    description:
      "Parses raw uploaded files into clean structured text and tables.",
  },
  {
    id: "wf-10",
    name: "health_risk_workflow",
    project: "Health_Risk_Project",
    owner: "aizendev",
    dateCreated: "November 5, 2026 at 03:09 PM",
    modifiedToday: false,
    status: "Active",
    version: "v2.0.1",
    steps: 5,
    description:
      "Consumes Foresight health risk predictions and generates structured risk advisories.",
  },
];

const INITIAL_OPENAPI_SPECS = [
  {
    id: "api-1",
    provider: "1Password",
    category: "Identity",
    subcategory: "Secrets",
    owner: "system",
    dateCreated: "October 1, 2026 at 03:15 PM",
    version: "3.0.3",
    endpoints: 18,
  },
  {
    id: "api-2",
    provider: "AbuseIPDB",
    category: "Security",
    subcategory: "Threat Intel",
    owner: "system",
    dateCreated: "October 1, 2026 at 03:15 PM",
    version: "3.0.1",
    endpoints: 6,
  },
  {
    id: "api-3",
    provider: "ActiveCampaign",
    category: "Marketing",
    subcategory: "Email Marketing",
    owner: "system",
    dateCreated: "October 1, 2026 at 03:15 PM",
    version: "3.0.0",
    endpoints: 24,
  },
  {
    id: "api-4",
    provider: "AlienVault OTX",
    category: "Security",
    subcategory: "Threat Intel",
    owner: "system",
    dateCreated: "October 1, 2026 at 03:15 PM",
    version: "3.0.2",
    endpoints: 14,
  },
  {
    id: "api-5",
    provider: "Amazon SES",
    category: "Email",
    subcategory: "Transactional",
    owner: "system",
    dateCreated: "October 1, 2026 at 03:15 PM",
    version: "3.0.1",
    endpoints: 12,
  },
  {
    id: "api-6",
    provider: "Amazon SP-API",
    category: "E-commerce",
    subcategory: "Marketplace",
    owner: "system",
    dateCreated: "October 1, 2026 at 03:15 PM",
    version: "3.0.3",
    endpoints: 42,
  },
  {
    id: "api-7",
    provider: "Apache Tika",
    category: "Utility",
    subcategory: "Document Parser",
    owner: "system",
    dateCreated: "October 1, 2026 at 03:15 PM",
    version: "3.0.0",
    endpoints: 5,
  },
];

const INITIAL_KBS = [
  {
    id: "kb-1",
    name: "dipa_docs",
    project: "dipa",
    documents: 95,
    lastModified: "2026-11-12 02:28:42+00:00",
    lastModifiedBy: "—",
    chunkStrategy: "Semantic + Section (512 tokens)",
    parser: "Apache Tika",
  },
];

const INITIAL_DAG_NODES = [
  {
    id: "node-ds-1",
    title: "wearable_device_source",
    stage: "DATASOURCE",
    status: "Configured",
    subLabel: "TYPE",
    subValue: "aws",
    x: 40,
    y: 70,
    config: {
      bucket: "aizen-wearables-raw-prod",
      region: "us-east-1",
      format: "parquet",
      pollInterval: "5m",
    },
  },
  {
    id: "node-ds-2",
    title: "health_risk_factors",
    stage: "DATASOURCE",
    status: "Configured",
    subLabel: "TYPE",
    subValue: "aws",
    x: 40,
    y: 225,
    config: {
      table: "clinical_risk_baseline_v2",
      region: "us-east-1",
      mode: "snapshot",
      schemaValidated: true,
    },
  },
  {
    id: "node-ds-3",
    title: "wearable_real_time_data",
    stage: "DATASOURCE",
    status: "Configured",
    subLabel: "TYPE",
    subValue: "kafka",
    x: 40,
    y: 380,
    config: {
      topic: "telemetry.wearables.vitals.v1",
      brokers: "kafka-01.internal:9092",
      consumerGroup: "foresight-health-risk",
      offsetReset: "latest",
    },
  },
  {
    id: "node-sink-1",
    title: "health_factors_sink",
    stage: "DATASINK",
    status: "Completed",
    subLabel: "TYPE",
    subValue: "static",
    x: 310,
    y: 80,
    config: {
      sinkType: "static",
      targetStore: "feast_offline_store",
      partitionBy: "patient_cohort",
      recordsWritten: "148,200",
    },
  },
  {
    id: "node-sink-2",
    title: "wearable_data_sink",
    stage: "DATASINK",
    status: "Completed",
    subLabel: "TYPE",
    subValue: "event",
    x: 310,
    y: 255,
    config: {
      sinkType: "event",
      windowSize: "60s tumbling",
      watermarkDelay: "10s",
      recordsWritten: "1,942,810",
    },
  },
  {
    id: "node-dataset-1",
    title: "health_risk_dataset",
    stage: "DATASET",
    status: "Completed",
    subLabel: "FEATURES",
    subValue: "24",
    x: 565,
    y: 175,
    config: {
      featuresCount: 24,
      joinKey: "subject_id + window_ts",
      trainSplit: "0.80",
      nullImputation: "median_by_cohort",
    },
  },
  {
    id: "node-exp-1",
    title: "health_risk_exp",
    stage: "TRAINING",
    status: "Completed",
    subLabel: "TYPE",
    subValue: "Deep Learning",
    x: 785,
    y: 175,
    config: {
      architecture: "Temporal Fusion / MLP",
      epochs: 35,
      batchSize: 128,
      rocAuc: "0.942",
    },
  },
  {
    id: "node-srv-1",
    title: "health_risk_endpoint",
    stage: "SERVING",
    status: "Active",
    subLabel: "ENDPOINT",
    subValue: "REST /v1/score",
    x: 995,
    y: 175,
    config: {
      replicas: 2,
      p99LatencyMs: "18ms",
      autoscaling: "CPU > 70%",
      endpointUrl: "/api/v1/servings/health_risk_endpoint/predict",
    },
  },
];

const INITIAL_EDGES = [
  { id: "e1", from: "node-ds-1", to: "node-sink-2" },
  { id: "e2", from: "node-ds-2", to: "node-sink-1" },
  { id: "e3", from: "node-ds-2", to: "node-sink-2" },
  { id: "e4", from: "node-ds-3", to: "node-sink-2" },
  { id: "e5", from: "node-sink-1", to: "node-dataset-1" },
  { id: "e6", from: "node-sink-2", to: "node-dataset-1" },
  { id: "e7", from: "node-dataset-1", to: "node-exp-1" },
  { id: "e8", from: "node-exp-1", to: "node-srv-1" },
];

// ============================================================================
// BRAND LOGO & SHARED COMPONENTS
// ============================================================================

function JKAIVerseBrandLogo({ collapsed }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="app-sidebar__logo-mark w-8 h-8 rounded-lg flex items-center justify-center shrink-0">
        <svg
          viewBox="0 0 24 24"
          className="w-5 h-5 text-white"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        >
          <path d="M12 3L20 18H4L12 3Z" />
          <circle cx="12" cy="13" r="2.5" fill="currentColor" stroke="none" />
        </svg>
      </div>
      {!collapsed && (
        <div className="leading-tight">
          <div className="app-sidebar__brand-name text-sm font-bold tracking-tight">
            JKAIVerse
          </div>
          <div className="app-sidebar__brand-subtitle text-xs font-semibold">
            AI Platform
          </div>
        </div>
      )}
    </div>
  );
}

function ToastBanner({ toast, onClose }) {
  if (!toast) return null;
  const isError = toast.type === "error";
  return (
    <div
      className="fixed bottom-5 right-5 z-50 max-w-md flex items-center gap-3 px-4 py-3 rounded-xl bg-slate-900 text-white shadow-lg border border-slate-700 text-xs"
      role={isError ? "alert" : "status"}
      aria-live={isError ? "assertive" : "polite"}
    >
      {isError ? (
        <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
      ) : (
        <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
      )}
      <span className="flex-1 leading-relaxed">{toast.message}</span>
      {toast.undo && (
        <button
          type="button"
          onClick={() => {
            toast.undo();
            onClose();
          }}
          className="font-semibold underline underline-offset-2"
        >
          Undo
        </button>
      )}
      <button
        type="button"
        onClick={onClose}
        className="text-slate-400 hover:text-white p-0.5 rounded transition-colors"
        aria-label="Dismiss notification"
      >
        <X className="w-3.5 h-3.5" />
      </button>
    </div>
  );
}

// ============================================================================
// 1. HOMEPAGE VIEW
// ============================================================================

function sparklinePoints(series) {
  const min = Math.min(...series);
  const spread = Math.max(...series) - min || 1;
  return series
    .map((value, index) => {
      const x = (index / (series.length - 1)) * 100;
      const y = 28 - ((value - min) / spread) * 22;
      return `${x},${y}`;
    })
    .join(" ");
}

function ProjectEmptyState({
  onOpenNewProject,
  onCreateSampleProject,
  isCreatingSampleProject,
}) {
  return (
    <section className="ui-empty-state">
      <h2 className="text-base font-semibold text-slate-900">
        Create your first project
      </h2>
      <p className="mx-auto mt-2 max-w-lg text-sm text-slate-500">
        Projects help organize your workflows, agents, and other resources.
        Create one to get started, or add a sample project to explore the demo.
      </p>
      <div className="mt-5 flex flex-wrap justify-center gap-2">
        <button
          type="button"
          className="ui-button ui-button--primary"
          onClick={onOpenNewProject}
        >
          <Plus aria-hidden="true" className="h-4 w-4" />
          Create your first project
        </button>
        <button
          type="button"
          className="ui-button ui-button--secondary"
          onClick={onCreateSampleProject}
          disabled={isCreatingSampleProject}
        >
          <Sparkles aria-hidden="true" className="h-4 w-4" />
          {isCreatingSampleProject
            ? "Creating sample..."
            : "Create sample project"}
        </button>
      </div>
    </section>
  );
}

function HomepageView({
  projects,
  onNavigate,
  onOpenNewProject,
  onCreateSampleProject,
  isCreatingSampleProject,
  onOpenNewWorkflow,
  selectedProjectFilter,
  onSelectProject,
  favorites,
  onToggleFavorite,
}) {
  const [range, setRange] = useState("1d");
  const [notifTab, setNotifTab] = useState("All");
  const notificationFilterLabel =
    notifTab === "Warn" ? "warning" : notifTab.toLowerCase();

  const cpuSeries = useMemo(() => {
    if (range === "1h") return [0.7, 0.8, 0.6, 0.9, 0.7, 0.8, 0.6, 0.7];
    if (range === "6h") return [0.6, 0.9, 1.1, 0.7, 0.8, 0.6, 0.7, 0.8];
    return [0.7, 0.7, 0.8, 0.7, 0.6, 0.7, 0.8, 0.7];
  }, [range]);

  const memSeries = useMemo(() => {
    if (range === "1h") return [15.0, 15.0, 15.1, 15.0, 15.0, 14.9, 15.0, 15.0];
    if (range === "6h") return [14.8, 15.0, 15.2, 15.0, 15.0, 15.1, 15.0, 15.0];
    return [15.0, 15.0, 15.0, 15.0, 15.0, 15.0, 15.0, 15.0];
  }, [range]);

  const cpuPoints = useMemo(() => sparklinePoints(cpuSeries), [cpuSeries]);
  const memoryPoints = useMemo(() => sparklinePoints(memSeries), [memSeries]);

  return (
    <div className="space-y-6">
      {/* Greeting Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Welcome back,
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            What would you like to build today?
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            className="ui-button ui-button--secondary"
            onClick={onOpenNewWorkflow}
          >
            <Plus aria-hidden="true" className="h-4 w-4" />
            Create workflow
          </button>
          <button
            type="button"
            className="ui-button ui-button--primary"
            onClick={onOpenNewProject}
          >
            <Plus aria-hidden="true" className="h-4 w-4" />
            Create project
          </button>
        </div>
      </div>

      <div className="quick-routes" aria-label="Common workspaces">
        <RouteShortcut route="studio" onNavigate={onNavigate} />
        <RouteShortcut route="workflows" onNavigate={onNavigate} />
        <RouteShortcut route="agents" onNavigate={onNavigate} />
      </div>

      {/* Platform telemetry + notifications */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Demo telemetry (7 cols) */}
        <section className="lg:col-span-7 rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Platform telemetry
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Demo data · not connected to live telemetry
              </p>
            </div>
            <div
              role="group"
              className="inline-flex items-center rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs"
              aria-label="Telemetry time range"
            >
              {["1d", "6h", "1h"].map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => setRange(r)}
                  aria-pressed={range === r}
                  className={`px-2.5 py-1 rounded-md font-medium transition-colors ${
                    range === r
                      ? "bg-white text-slate-900 border border-slate-300 shadow-2xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  {r}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
            <article className="rounded-lg border border-slate-200 bg-slate-50/60 p-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-xs font-medium text-slate-600">
                    CPU usage
                  </h3>
                  <p className="mt-1 text-lg font-semibold text-slate-900">
                    {cpuSeries[cpuSeries.length - 1].toFixed(1)} cores
                  </p>
                </div>
                <span className="text-[11px] text-slate-500">Last {range}</span>
              </div>
              <div className="mt-2">
                <svg
                  viewBox="0 0 100 28"
                  role="img"
                  aria-label={`Illustrative CPU usage trend for the last ${range}`}
                  preserveAspectRatio="none"
                  className="h-8 w-full"
                >
                  <polyline
                    fill="none"
                    stroke="#8B5CF6"
                    strokeWidth="2"
                    vectorEffect="non-scaling-stroke"
                    points={cpuPoints}
                  />
                </svg>
              </div>
            </article>
            <article className="rounded-lg border border-slate-200 bg-slate-50/60 p-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-xs font-medium text-slate-600">
                    Memory usage
                  </h3>
                  <p className="mt-1 text-lg font-semibold text-slate-900">
                    ~15.0 GB
                  </p>
                </div>
                <span className="text-[11px] text-slate-500">Last {range}</span>
              </div>
              <div className="mt-2">
                <svg
                  viewBox="0 0 100 28"
                  role="img"
                  aria-label={`Illustrative memory usage trend for the last ${range}`}
                  preserveAspectRatio="none"
                  className="h-8 w-full"
                >
                  <polyline
                    fill="none"
                    stroke="#38BDF8"
                    strokeWidth="2"
                    vectorEffect="non-scaling-stroke"
                    points={memoryPoints}
                  />
                </svg>
              </div>
            </article>
          </div>
        </section>

        {/* Notifications Card (5 cols) */}
        <div className="lg:col-span-5 rounded-xl border border-slate-200 bg-white p-5 flex flex-col">
          <div className="flex items-center justify-between gap-2 mb-4">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-semibold text-slate-900">
                Notifications
              </h2>
              <button
                type="button"
                onClick={() => onNavigate("notifications")}
                className="w-6 h-6 rounded-md border border-slate-200 flex items-center justify-center text-slate-500 hover:text-slate-900 hover:bg-slate-50"
                aria-label="Open notifications center"
              >
                <ArrowRight className="w-3.5 h-3.5 -rotate-45" />
              </button>
            </div>
            <div className="inline-flex items-center gap-1">
              {["All", "Warn", "Alert", "Info"].map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setNotifTab(tab)}
                  className={`px-2.5 py-1 rounded-full text-xs font-medium border transition-colors ${
                    notifTab === tab
                      ? "bg-slate-900 text-white border-slate-900"
                      : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>
          </div>

          <div className="flex-1 flex flex-col items-center justify-center py-12 text-center">
            <div className="w-10 h-10 rounded-full bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-400 mb-3">
              <Bell className="w-5 h-5" />
            </div>
            <div className="text-sm font-medium text-slate-700">
              {notifTab === "All"
                ? "No notifications yet"
                : `No ${notificationFilterLabel} notifications yet`}
            </div>
            <div className="text-xs text-slate-400 mt-1">
              {notifTab === "All"
                ? "New alerts and activity will appear here."
                : `New ${notificationFilterLabel} notifications will appear here.`}
            </div>
          </div>
        </div>
      </div>

      {/* Recent projects */}
      <div>
        <div className="flex items-center justify-between gap-3 mb-3">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-semibold text-slate-900">
              Your projects
            </h2>
            {selectedProjectFilter && (
              <span className="inline-flex items-center gap-1.5 text-xs px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
                Active context: {selectedProjectFilter}
                <button
                  type="button"
                  onClick={() => onSelectProject("")}
                  className="hover:text-indigo-900"
                  aria-label="Clear project filter"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            )}
          </div>
        </div>

        {projects.length === 0 ? (
          <ProjectEmptyState
            onOpenNewProject={onOpenNewProject}
            onCreateSampleProject={onCreateSampleProject}
            isCreatingSampleProject={isCreatingSampleProject}
          />
        ) : (
          <div className="project-list">
            {projects.slice(0, 5).map((project) => {
              const resource = {
                id: `project:${project.id}`,
                kind: "project",
                label: project.name,
                projectId: project.id,
                projectName: project.name,
                route: "projects",
              };
              return (
                <div className="project-list__row" key={project.id}>
                  <button
                    type="button"
                    className="project-list__open"
                    aria-current={
                      selectedProjectFilter === project.name
                        ? "true"
                        : undefined
                    }
                    onClick={() => {
                      onSelectProject(project.name);
                      onNavigate("projects", resource);
                    }}
                  >
                    <span className="project-list__name">{project.name}</span>
                    <span className="project-list__description">
                      {project.description || project.updatedLabel}
                    </span>
                  </button>
                  <FavoriteToggle
                    resource={resource}
                    favorites={favorites}
                    onToggle={onToggleFavorite}
                  />
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

function ProjectsView({
  projects,
  selectedProjectFilter,
  onSelectProject,
  onNavigate,
  onOpenNewProject,
  favorites,
  onToggleFavorite,
}) {
  const visibleProjects = selectedProjectFilter
    ? projects.filter((project) => project.name === selectedProjectFilter)
    : projects;

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Projects
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Select a project to set your workspace context.
          </p>
        </div>
        <button
          type="button"
          className="ui-button ui-button--primary"
          onClick={onOpenNewProject}
        >
          <Plus aria-hidden="true" className="h-4 w-4" />
          New project
        </button>
      </div>
      {visibleProjects.length === 0 ? (
        <p className="ui-empty-state">No projects match this selection.</p>
      ) : (
        <div className="project-list">
          {visibleProjects.map((project) => {
            const resource = {
              id: `project:${project.id}`,
              kind: "project",
              label: project.name,
              projectId: project.id,
              projectName: project.name,
              route: "projects",
            };
            return (
              <div className="project-list__row" key={project.id}>
                <button
                  type="button"
                  className="project-list__open"
                  aria-current={
                    selectedProjectFilter === project.name ? "true" : undefined
                  }
                  onClick={() => {
                    if (selectedProjectFilter === project.name) {
                      onSelectProject("");
                    } else {
                      onSelectProject(project.name);
                      onNavigate("projects", resource);
                    }
                  }}
                >
                  <span className="project-list__name">{project.name}</span>
                  <span className="project-list__description">
                    {project.description || project.updatedLabel}
                  </span>
                </button>
                <FavoriteToggle
                  resource={resource}
                  favorites={favorites}
                  onToggle={onToggleFavorite}
                />
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}

// ============================================================================
// 2. FORESIGHT STUDIO (VISUAL ML PIPELINE DAG CANVAS)
// ============================================================================

function ForesightStudioView({ onNotify }) {
  const [nodes, setNodes] = useState(INITIAL_DAG_NODES);
  const [edges, setEdges] = useState(INITIAL_EDGES);
  const [selectedNodeId, setSelectedNodeId] = useState("node-dataset-1");
  const [dirty, setDirty] = useState(true);
  const [lastSaved, setLastSaved] = useState("11/6/2026, 6:00:00 AM");
  const [zoom, setZoom] = useState(0.95);
  const [connectSourceId, setConnectSourceId] = useState("");
  const [isRunning, setIsRunning] = useState(false);

  const selectedNode = useMemo(
    () => nodes.find((n) => n.id === selectedNodeId) || null,
    [nodes, selectedNodeId],
  );

  const stageTheme = (stage) => {
    switch (stage) {
      case "DATASOURCE":
        return {
          border: "border-indigo-400",
          badge: "bg-indigo-100 text-indigo-700",
          statusBadge: "ui-badge ui-badge--neutral",
          icon: <Table className="w-3.5 h-3.5 text-indigo-600" />,
        };
      case "DATASINK":
        return {
          border: "border-violet-400",
          badge: "bg-violet-100 text-violet-700",
          statusBadge: "ui-badge ui-badge--success",
          icon: <Anchor className="w-3.5 h-3.5 text-violet-600" />,
        };
      case "DATASET":
        return {
          border: "border-emerald-400",
          badge: "bg-emerald-100 text-emerald-700",
          statusBadge: "ui-badge ui-badge--success",
          icon: <Database className="w-3.5 h-3.5 text-emerald-600" />,
        };
      case "TRAINING":
        return {
          border: "border-amber-400",
          badge: "bg-amber-100 text-amber-700",
          statusBadge: "ui-badge ui-badge--success",
          icon: <FlaskConical className="w-3.5 h-3.5 text-amber-600" />,
        };
      default:
        return {
          border: "border-pink-400",
          badge: "bg-pink-100 text-pink-700",
          statusBadge: "ui-badge ui-badge--success",
          icon: <Rocket className="w-3.5 h-3.5 text-pink-600" />,
        };
    }
  };

  const handleAddNode = () => {
    const idx = nodes.length + 1;
    const newNode = {
      id: `node-custom-${Date.now()}`,
      title: `feature_extractor_${idx}`,
      stage: "DATASET",
      status: "Configured",
      subLabel: "FEATURES",
      subValue: String(24 + idx * 4),
      x: 565,
      y: 345,
      config: {
        featuresCount: 24 + idx * 4,
        joinKey: "subject_id",
        trainSplit: "0.80",
        nullImputation: "zero_fill",
      },
    };
    setNodes((prev) => [...prev, newNode]);
    setSelectedNodeId(newNode.id);
    setDirty(true);
    onNotify(`Added node "${newNode.title}" to pipeline DAG.`);
  };

  const handleDuplicateSelected = () => {
    if (!selectedNode) return;
    const copy = {
      ...selectedNode,
      id: `node-copy-${Date.now()}`,
      title: `${selectedNode.title}_copy`,
      x: selectedNode.x + 36,
      y: selectedNode.y + 44,
    };
    setNodes((prev) => [...prev, copy]);
    setSelectedNodeId(copy.id);
    setDirty(true);
    onNotify(`Duplicated "${selectedNode.title}".`);
  };

  const handleAutoLayout = () => {
    const cols = {
      DATASOURCE: { x: 40, yStart: 70, gap: 155, idx: 0 },
      DATASINK: { x: 310, yStart: 85, gap: 165, idx: 0 },
      DATASET: { x: 565, yStart: 175, gap: 150, idx: 0 },
      TRAINING: { x: 785, yStart: 175, gap: 150, idx: 0 },
      SERVING: { x: 995, yStart: 175, gap: 150, idx: 0 },
    };
    setNodes((prev) =>
      prev.map((n) => {
        const col = cols[n.stage] || cols.DATASET;
        const y = col.yStart + col.idx * col.gap;
        col.idx += 1;
        return { ...n, x: col.x, y };
      }),
    );
    setDirty(true);
    onNotify("Applied structured left-to-right DAG layout.");
  };

  const handleRunPipeline = () => {
    setIsRunning(true);
    onNotify("Executing health_risk_prediction pipeline across stages...");
    setTimeout(() => {
      setNodes((prev) =>
        prev.map((n) =>
          n.stage === "DATASOURCE" ? n : { ...n, status: "Completed" },
        ),
      );
      setIsRunning(false);
      onNotify(
        "Pipeline run completed: 24 features validated, health_risk_exp ROC-AUC 0.942.",
      );
    }, 650);
  };

  const handleExportDag = () => {
    const payload = JSON.stringify(
      { pipeline: "health_risk_prediction", nodes, edges },
      null,
      2,
    );
    const blob = new Blob([payload], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "health_risk_prediction_dag.json";
    a.click();
    URL.revokeObjectURL(url);
    onNotify("Exported pipeline DAG JSON.");
  };

  const handleSaveChanges = () => {
    setDirty(false);
    setLastSaved("12/15/2026, 5:16:00 PM");
    onNotify("Saved Foresight pipeline changes for health_risk_prediction.");
  };

  const handleUpdateSelectedNode = (field, value) => {
    if (!selectedNode) return;
    setNodes((prev) =>
      prev.map((n) => {
        if (n.id !== selectedNode.id) return n;
        if (field === "title" || field === "subValue" || field === "status") {
          return { ...n, [field]: value };
        }
        return {
          ...n,
          config: {
            ...n.config,
            [field]: value,
          },
        };
      }),
    );
    setDirty(true);
  };

  const handleConnectEdge = (targetId) => {
    if (!connectSourceId || connectSourceId === targetId) {
      setConnectSourceId(targetId);
      return;
    }
    const exists = edges.some(
      (e) => e.from === connectSourceId && e.to === targetId,
    );
    if (!exists) {
      setEdges((prev) => [
        ...prev,
        { id: `e-${Date.now()}`, from: connectSourceId, to: targetId },
      ]);
      setDirty(true);
      onNotify("Connected pipeline stage edge.");
    }
    setConnectSourceId("");
  };

  return (
    <div className="space-y-4">
      {/* Top Pipeline Breadcrumb & Save Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-slate-200 rounded-xl px-4 py-3">
        <div className="flex items-center gap-2 text-xs sm:text-sm">
          <span className="text-slate-500">Pipelines</span>
          <span className="text-slate-400">&gt;</span>
          <span className="text-slate-500">Health_Care</span>
          <span className="text-slate-400">&gt;</span>
          <span className="font-semibold text-slate-900">
            health_risk_prediction
          </span>
          <Info className="w-3.5 h-3.5 text-slate-400 ml-1" />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {dirty ? (
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-xs font-medium">
              <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
              <span>Unsaved changes</span>
              <span className="text-amber-600/80">
                • Last saved {lastSaved}
              </span>
            </div>
          ) : (
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-medium">
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>Saved • {lastSaved}</span>
            </div>
          )}

          <button
            type="button"
            onClick={handleSaveChanges}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold shadow-2xs transition-colors"
          >
            <Save className="w-3.5 h-3.5" />
            Save Changes
          </button>
        </div>
      </div>

      {/* Main Canvas + Inspector Layout */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        {/* DAG Canvas (9 cols on xl) */}
        <div className="xl:col-span-9 relative rounded-xl border border-slate-200 bg-[#F8FAFC] overflow-hidden min-h-[540px]">
          {/* Subtle Dot Grid Background */}
          <div
            className="absolute inset-0 opacity-60 pointer-events-none"
            style={{
              backgroundImage: "radial-gradient(#CBD5E1 1px, transparent 1px)",
              backgroundSize: "18px 18px",
            }}
          />

          {/* Floating Top-Left Toolbar */}
          <div className="absolute top-3.5 left-3.5 z-20 inline-flex items-center gap-1 bg-white border border-slate-200 rounded-xl p-1.5 shadow-sm">
            <button
              type="button"
              onClick={handleAddNode}
              className="p-1.5 rounded-lg text-slate-700 hover:bg-slate-100"
              title="Add Pipeline Node"
            >
              <Plus className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={handleDuplicateSelected}
              className="p-1.5 rounded-lg text-slate-700 hover:bg-slate-100"
              title="Duplicate Selected Node"
            >
              <Copy className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={handleRunPipeline}
              className={`p-1.5 rounded-lg text-slate-700 hover:bg-slate-100 ${
                isRunning ? "animate-spin text-indigo-600" : ""
              }`}
              title="Run / Refresh Pipeline"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={handleExportDag}
              className="p-1.5 rounded-lg text-slate-700 hover:bg-slate-100"
              title="Export Pipeline JSON"
            >
              <Download className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={handleAutoLayout}
              className="p-1.5 rounded-lg text-slate-700 hover:bg-slate-100"
              title="Auto-Layout DAG"
            >
              <Wand2 className="w-4 h-4" />
            </button>
            <div className="h-4 w-px bg-slate-200 mx-0.5" />
            <button
              type="button"
              onClick={() =>
                onNotify(
                  "Foresight AI Copilot: Suggesting feature lag window optimization on wearable_data_sink.",
                )
              }
              className="p-1.5 rounded-lg text-indigo-600 hover:bg-indigo-50"
              title="AI Pipeline Assistant"
            >
              <Bot className="w-4 h-4" />
            </button>
          </div>

          {/* Connection Mode Banner */}
          {connectSourceId && (
            <div className="absolute top-3.5 left-64 z-20 inline-flex items-center gap-2 bg-indigo-600 text-white text-xs font-medium px-3 py-1.5 rounded-lg shadow-sm">
              <span>Click a target node to connect edge</span>
              <button
                type="button"
                onClick={() => setConnectSourceId("")}
                className="underline hover:text-indigo-100"
              >
                Cancel
              </button>
            </div>
          )}

          {/* Top-Right Zoom Controls */}
          <div className="absolute top-3.5 right-3.5 z-20 flex flex-col bg-white border border-slate-200 rounded-xl p-1 shadow-sm">
            <button
              type="button"
              onClick={() =>
                setZoom((z) => Math.min(1.25, +(z + 0.1).toFixed(2)))
              }
              className="p-1.5 rounded-lg text-slate-700 hover:bg-slate-100"
              title="Zoom In"
            >
              <ZoomIn className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() =>
                setZoom((z) => Math.max(0.65, +(z - 0.1).toFixed(2)))
              }
              className="p-1.5 rounded-lg text-slate-700 hover:bg-slate-100"
              title="Zoom Out"
            >
              <ZoomOut className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => setZoom(0.95)}
              className="p-1.5 rounded-lg text-slate-700 hover:bg-slate-100"
              title="Reset Fit"
            >
              <Maximize2 className="w-4 h-4" />
            </button>
          </div>

          {/* Interactive SVG Edges + Node Cards */}
          <div
            className="relative w-[1240px] h-[520px] origin-top-left transition-transform duration-150"
            style={{ transform: `scale(${zoom})` }}
          >
            <svg
              className="absolute inset-0 w-full h-full pointer-events-none"
              viewBox="0 0 1240 520"
            >
              {edges.map((edge) => {
                const src = nodes.find((n) => n.id === edge.from);
                const dst = nodes.find((n) => n.id === edge.to);
                if (!src || !dst) return null;
                const x1 = src.x + 196;
                const y1 = src.y + 42;
                const x2 = dst.x;
                const y2 = dst.y + 42;
                const midX = (x1 + x2) / 2;
                const isHighlighted =
                  selectedNodeId === src.id || selectedNodeId === dst.id;
                return (
                  <path
                    key={edge.id}
                    d={`M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2} ${y2}`}
                    fill="none"
                    stroke={isHighlighted ? "#6366F1" : "#94A3B8"}
                    strokeWidth={isHighlighted ? "2.2" : "1.6"}
                  />
                );
              })}
            </svg>

            {nodes.map((node) => {
              const theme = stageTheme(node.stage);
              const isSelected = node.id === selectedNodeId;
              return (
                <div
                  key={node.id}
                  onClick={() => {
                    if (connectSourceId) {
                      handleConnectEdge(node.id);
                    } else {
                      setSelectedNodeId(node.id);
                    }
                  }}
                  style={{
                    left: `${node.x}px`,
                    top: `${node.y}px`,
                    width: "196px",
                  }}
                  className={`absolute cursor-pointer rounded-xl bg-white border-2 p-3 shadow-2xs transition-all ${
                    theme.border
                  } ${isSelected ? "ring-2 ring-indigo-500 shadow-md" : "hover:shadow-sm"}`}
                >
                  <div className="flex items-center gap-1.5 mb-2">
                    {theme.icon}
                    <span className="text-xs font-semibold text-slate-900 truncate">
                      {node.title}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 mb-2.5">
                    <span
                      className={`text-[10px] font-bold px-1.5 py-0.5 rounded uppercase ${theme.badge}`}
                    >
                      {node.stage}
                    </span>
                    <span className={theme.statusBadge}>{node.status}</span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] pt-1.5 border-t border-slate-100">
                    <span className="text-slate-400 font-semibold uppercase">
                      {node.subLabel}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[10px]">
                      {node.subValue}
                    </span>
                  </div>

                  {/* Connector Trigger Port */}
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleConnectEdge(node.id);
                    }}
                    title="Connect edge from/to this node"
                    className={`mt-2 w-full text-[10px] py-0.5 rounded border text-center transition-colors ${
                      connectSourceId === node.id
                        ? "bg-indigo-600 text-white border-indigo-600"
                        : "bg-slate-50 text-slate-500 border-slate-200 hover:bg-slate-100"
                    }`}
                  >
                    {connectSourceId === node.id
                      ? "Source Selected..."
                      : "Link Stage"}
                  </button>
                </div>
              );
            })}
          </div>

          <div className="absolute bottom-2.5 right-3.5 text-[11px] font-medium text-slate-400 pointer-events-none">
            React Flow • Zoom {Math.round(zoom * 100)}%
          </div>
        </div>

        {/* Right Node Inspector Drawer (3 cols on xl) */}
        <div className="xl:col-span-3 rounded-xl border border-slate-200 bg-white p-4 flex flex-col justify-between">
          {selectedNode ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
                <div>
                  <div className="text-[10px] font-bold uppercase tracking-wider text-indigo-600">
                    Node Inspector
                  </div>
                  <div className="text-sm font-semibold text-slate-900 mt-0.5">
                    {selectedNode.title}
                  </div>
                </div>
                <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                  {selectedNode.stage}
                </span>
              </div>

              <div className="space-y-3 text-xs">
                <div>
                  <label className="block font-medium text-slate-700 mb-1">
                    Node Name
                  </label>
                  <input
                    type="text"
                    value={selectedNode.title}
                    onChange={(e) =>
                      handleUpdateSelectedNode("title", e.target.value)
                    }
                    className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 text-slate-900 focus:outline-none focus:border-indigo-500"
                  />
                </div>

                <div>
                  <label className="block font-medium text-slate-700 mb-1">
                    {selectedNode.subLabel} Value
                  </label>
                  <input
                    type="text"
                    value={selectedNode.subValue}
                    onChange={(e) =>
                      handleUpdateSelectedNode("subValue", e.target.value)
                    }
                    className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 font-mono text-slate-900 focus:outline-none focus:border-indigo-500"
                  />
                </div>

                <div>
                  <label className="block font-medium text-slate-700 mb-1">
                    Execution Status
                  </label>
                  <select
                    value={selectedNode.status}
                    onChange={(e) =>
                      handleUpdateSelectedNode("status", e.target.value)
                    }
                    className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-900 focus:outline-none focus:border-indigo-500"
                  >
                    <option value="Configured">Configured</option>
                    <option value="Completed">Completed</option>
                    <option value="Active">Active</option>
                  </select>
                </div>

                <div className="pt-2 border-t border-slate-100 space-y-2">
                  <div className="text-[11px] font-semibold text-slate-600">
                    Stage Parameters
                  </div>
                  {Object.entries(selectedNode.config || {}).map(([k, v]) => (
                    <div key={k}>
                      <label className="block text-[11px] text-slate-500 mb-0.5">
                        {k}
                      </label>
                      <input
                        type="text"
                        value={String(v)}
                        onChange={(e) =>
                          handleUpdateSelectedNode(k, e.target.value)
                        }
                        className="w-full px-2.5 py-1 rounded-md border border-slate-200 bg-slate-50 text-slate-800 text-xs"
                      />
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-500 py-12 text-center">
              Click any node in the DAG canvas to inspect or edit parameters.
            </div>
          )}

          <div className="pt-3 mt-4 border-t border-slate-100 text-[11px] text-slate-500">
            Changes update pipeline state and flag unsaved edits until saved.
          </div>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// 3. WORKFLOWS & 6-STEP PACKAGE WORKFLOW MODAL
// ============================================================================

function PackageWorkflowModal({ workflow, onClose, onRegisterPackage }) {
  const [step, setStep] = useState(2); // Opens on Step 2: Setup as observed
  const [pathways, setPathways] = useState({
    externalHttp: false,
    substep: false,
    orchestratorSpawn: false,
    a2a: false,
  });
  const [packageId, setPackageId] = useState(`pkg_${workflow.name}_v1`);
  const [version, setVersion] = useState(workflow.version || "v1.0.0");
  const [includeHitl, setIncludeHitl] = useState(false);

  const selectedPathwayCount = Object.values(pathways).filter(Boolean).length;

  const togglePathway = (key) => {
    setPathways((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const stepsList = [
    { num: 1, title: "Version", desc: "Pick or register a version" },
    { num: 2, title: "Setup", desc: "Manifest & invocation pathways" },
    { num: 3, title: "Build", desc: "AI metadata + A2A skill pipeline" },
    { num: 4, title: "Review", desc: "Inspect & edit artifacts" },
    { num: 5, title: "Validate", desc: "Run R1-R15 checks" },
    { num: 6, title: "Register", desc: "Finalise & persist to storage" },
  ];

  const rChecks = [
    {
      code: "R1–R4",
      label: "Schema & contract type validation (verdict, analysis, evidence)",
      ok: true,
    },
    {
      code: "R5–R8",
      label: "Invocation pathway & skill descriptor integrity",
      ok: selectedPathwayCount > 0,
    },
    {
      code: "R9–R12",
      label: "Secret & identity registry reference verification",
      ok: true,
    },
    {
      code: "R13–R15",
      label: "Human-in-the-loop (HITL) phase & timeout policy check",
      ok: true,
    },
  ];

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-[1px] flex items-center justify-center p-4">
      <div className="bg-white border border-slate-200 rounded-2xl shadow-xl w-full max-w-4xl max-h-[90vh] flex flex-col overflow-hidden">
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200">
          <div>
            <div className="text-base font-bold text-slate-900">
              Package Workflow —{" "}
              <span className="font-mono text-indigo-700">{workflow.name}</span>
            </div>
            <div className="text-xs text-slate-500">
              Project: {workflow.project} • Owner: {workflow.owner}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body: Left Stepper + Right Stage Content */}
        <div className="flex-1 grid grid-cols-1 md:grid-cols-12 overflow-y-auto">
          {/* Left Stepper (4 cols) */}
          <div className="md:col-span-4 bg-slate-50/80 border-r border-slate-200 p-4 space-y-2">
            {stepsList.map((s) => {
              const isCompleted = s.num < step;
              const isActive = s.num === step;
              return (
                <button
                  key={s.num}
                  type="button"
                  onClick={() => setStep(s.num)}
                  className={`w-full text-left flex items-start gap-3 p-2.5 rounded-xl transition-colors ${
                    isActive
                      ? "bg-white border border-indigo-200 shadow-2xs"
                      : "hover:bg-white/70"
                  }`}
                >
                  <div
                    className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0 mt-0.5 ${
                      isCompleted
                        ? "bg-emerald-500 text-white"
                        : isActive
                          ? "bg-indigo-600 text-white"
                          : "bg-slate-200 text-slate-600"
                    }`}
                  >
                    {isCompleted ? <Check className="w-3.5 h-3.5" /> : s.num}
                  </div>
                  <div>
                    <div
                      className={`text-xs font-semibold ${
                        isActive ? "text-indigo-700" : "text-slate-800"
                      }`}
                    >
                      {s.title}
                    </div>
                    <div className="text-[11px] text-slate-500 leading-snug">
                      {s.desc}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>

          {/* Right Stage Panel (8 cols) */}
          <div className="md:col-span-8 p-6 space-y-5 text-xs">
            {step === 1 && (
              <div className="space-y-4">
                <h3 className="text-sm font-bold text-slate-900">
                  1. Pick or register a version
                </h3>
                <p className="text-slate-500">
                  Select a semantic release version for packaging{" "}
                  <code className="text-slate-800">{workflow.name}</code>.
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block font-medium text-slate-700 mb-1">
                      Release Version
                    </label>
                    <input
                      type="text"
                      value={version}
                      onChange={(e) => setVersion(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 font-mono"
                    />
                  </div>
                  <div>
                    <label className="block font-medium text-slate-700 mb-1">
                      Package ID
                    </label>
                    <input
                      type="text"
                      value={packageId}
                      onChange={(e) => setPackageId(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 font-mono"
                    />
                  </div>
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-5">
                <div>
                  <h3 className="text-sm font-bold text-slate-900">Setup</h3>
                  <p className="text-slate-500 mt-0.5">
                    Manifest &amp; invocation pathways
                  </p>
                </div>

                <div>
                  <div className="font-semibold text-slate-800 mb-1">
                    Invocation Pathways
                  </div>
                  <p className="text-slate-500 mb-3">
                    Select at least one pathway. These are the ways another
                    workflow or an A2A client can call this package.
                  </p>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {[
                      {
                        key: "externalHttp",
                        title: "External HTTP",
                        desc: "Direct REST / webhook invocation",
                      },
                      {
                        key: "substep",
                        title: "Substep",
                        desc: "Called as a sub-step within a parent workflow",
                      },
                      {
                        key: "orchestratorSpawn",
                        title: "Orchestrator Spawn",
                        desc: "Spawned by an AI orchestrator agent",
                      },
                      {
                        key: "a2a",
                        title: "A2A (Agent-to-Agent)",
                        desc: "Exposed via A2A protocol Skill descriptor",
                      },
                    ].map((item) => (
                      <label
                        key={item.key}
                        className={`flex items-start gap-2.5 p-3 rounded-xl border cursor-pointer transition-colors ${
                          pathways[item.key]
                            ? "border-indigo-500 bg-indigo-50/40"
                            : "border-slate-200 hover:bg-slate-50"
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={pathways[item.key]}
                          onChange={() => togglePathway(item.key)}
                          className="mt-0.5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <div>
                          <div className="font-semibold text-slate-900">
                            {item.title}
                          </div>
                          <div className="text-[11px] text-slate-500 mt-0.5">
                            {item.desc}
                          </div>
                        </div>
                      </label>
                    ))}
                  </div>

                  {selectedPathwayCount === 0 && (
                    <p className="text-rose-600 font-medium mt-2">
                      Select at least one pathway to continue. With none
                      selected, no other workflow or A2A client can invoke this
                      package.
                    </p>
                  )}
                </div>

                {/* Derived Output Contracts */}
                <div className="space-y-2 pt-2 border-t border-slate-100">
                  <div className="font-semibold text-slate-800">
                    Contracts derived for{" "}
                    <span className="font-mono text-slate-900">
                      {workflow.name}
                    </span>
                  </div>
                  <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden">
                    {[
                      {
                        name: "initial_results",
                        label: "Initial Results",
                        tier: "must_read",
                        kind: "verdict",
                        fields: "3 fields",
                      },
                      {
                        name: "processing_results",
                        label: "Processing Results",
                        tier: "recommended",
                        kind: "analysis",
                        fields: "2 fields",
                      },
                      {
                        name: "intermediate_state",
                        label: "Intermediate State",
                        tier: "recommended",
                        kind: "analysis",
                        fields: "2 fields",
                      },
                      {
                        name: "final_context",
                        label: "Final Context",
                        tier: "supplemental",
                        kind: "evidence",
                        fields: "2 fields",
                      },
                    ].map((c) => (
                      <div
                        key={c.name}
                        className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 bg-white"
                      >
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-semibold text-slate-800">
                            {c.name}
                          </span>
                          <span className="text-slate-500">{c.label}</span>
                        </div>
                        <div className="flex items-center gap-1.5 text-[10px]">
                          <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 font-medium">
                            {c.tier}
                          </span>
                          <span className="px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 font-medium">
                            {c.kind}
                          </span>
                          <span className="px-1.5 py-0.5 rounded border border-slate-200 text-slate-600">
                            {c.fields}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Review Notes & Package Manifest */}
                <div className="rounded-xl bg-amber-50/70 border border-amber-200 p-3 text-amber-900 space-y-1.5">
                  <div className="font-bold text-[10px] uppercase tracking-wider text-amber-800">
                    Review Notes
                  </div>
                  <p className="text-[11px]">
                    {includeHitl
                      ? "HITL phases block configured — semantic approval sections enabled."
                      : "NOTE: No HITL phases found — sections grouped by step execution order quartile. Add a hitl.phases block to get semantically named sections."}
                  </p>
                  <button
                    type="button"
                    onClick={() => setIncludeHitl((v) => !v)}
                    className="text-[11px] font-semibold underline text-amber-900 hover:text-amber-700"
                  >
                    {includeHitl
                      ? "Remove hitl.phases preview"
                      : "Simulate adding hitl.phases block"}
                  </button>
                </div>

                <div className="grid grid-cols-2 gap-4 pt-2 border-t border-slate-100">
                  <div>
                    <div className="text-[11px] text-slate-400">Package ID</div>
                    <div className="font-mono text-slate-800 mt-0.5">
                      {selectedPathwayCount > 0 ? packageId : "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-400">Version</div>
                    <div className="font-mono text-slate-800 mt-0.5">
                      {selectedPathwayCount > 0 ? version : "—"}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-slate-900">
                  3. Build — AI Metadata + A2A Skill Pipeline
                </h3>
                <p className="text-slate-500">
                  Generated manifest artifacts for{" "}
                  <code className="text-slate-800">{workflow.name}</code> (
                  {version}).
                </p>
                <pre className="p-3.5 rounded-xl bg-slate-900 text-slate-100 font-mono text-[11px] overflow-x-auto leading-relaxed">
                  {JSON.stringify(
                    {
                      package_id: packageId,
                      version,
                      source_workflow: workflow.name,
                      project: workflow.project,
                      pathways,
                      a2a_skill_generated: pathways.a2a,
                      hitl_phases_enabled: includeHitl,
                    },
                    null,
                    2,
                  )}
                </pre>
              </div>
            )}

            {step === 4 && (
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-slate-900">
                  4. Review — Inspect &amp; Edit Artifacts
                </h3>
                <div className="rounded-xl border border-slate-200 p-4 space-y-2 bg-slate-50/50">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Target Workflow</span>
                    <span className="font-semibold text-slate-900">
                      {workflow.name}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Enabled Pathways</span>
                    <span className="font-mono text-slate-900">
                      {selectedPathwayCount > 0
                        ? Object.entries(pathways)
                            .filter(([, v]) => v)
                            .map(([k]) => k)
                            .join(", ")
                        : "None selected"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">
                      Output Contract Sections
                    </span>
                    <span className="font-semibold text-slate-900">
                      4 contracts (9 fields)
                    </span>
                  </div>
                </div>
              </div>
            )}

            {step === 5 && (
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-slate-900">
                  5. Validate — Run R1–R15 Checks
                </h3>
                <div className="space-y-2">
                  {rChecks.map((chk) => (
                    <div
                      key={chk.code}
                      className="flex items-center justify-between p-3 rounded-xl border border-slate-200 bg-white"
                    >
                      <div>
                        <span className="font-mono font-bold text-indigo-700 mr-2">
                          {chk.code}
                        </span>
                        <span className="text-slate-700">{chk.label}</span>
                      </div>
                      <span
                        className={`ui-badge ${
                          chk.ok ? "ui-badge--success" : "ui-badge--warning"
                        }`}
                      >
                        {chk.ok ? "PASSED" : "NEEDS PATHWAY"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {step === 6 && (
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-slate-900">
                  6. Register — Finalise &amp; Persist to Storage
                </h3>
                <p className="text-slate-500">
                  Persist package{" "}
                  <code className="text-slate-800">{packageId}</code> ({version}
                  ) to the registry so it can be invoked via configured pathways
                  or deployed.
                </p>
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 text-emerald-900">
                  Ready to register package for <strong>{workflow.name}</strong>{" "}
                  in project <strong>{workflow.project}</strong>.
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Footer Controls */}
        <div className="flex items-center justify-between px-6 py-3.5 border-t border-slate-200 bg-slate-50/60 text-xs">
          <button
            type="button"
            onClick={() => (step > 1 ? setStep(step - 1) : onClose())}
            className="px-4 py-2 rounded-lg border border-slate-300 bg-white text-slate-700 font-semibold hover:bg-slate-50"
          >
            {step > 1 ? "Back" : "Cancel"}
          </button>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-3.5 py-2 rounded-lg text-slate-600 font-medium hover:bg-slate-200/60"
            >
              Cancel
            </button>
            {step < 6 ? (
              <button
                type="button"
                disabled={step === 2 && selectedPathwayCount === 0}
                onClick={() => setStep(step + 1)}
                className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-lg font-semibold transition-colors ${
                  step === 2 && selectedPathwayCount === 0
                    ? "bg-slate-200 text-slate-400 cursor-not-allowed"
                    : "bg-indigo-600 text-white hover:bg-indigo-700"
                }`}
              >
                <span>Next</span>
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => {
                  onRegisterPackage({
                    workflowName: workflow.name,
                    packageId,
                    version,
                    pathways,
                  });
                  onClose();
                }}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-slate-900 text-white font-semibold hover:bg-slate-800"
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Register Package</span>
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function WorkflowsView({
  workflows,
  projectsCount,
  selectedProjectFilter,
  createWorkflowRequest,
  onWorkflowCreateRequestHandled,
  onAddWorkflow,
  onRefresh,
  onNotify,
}) {
  const [search, setSearch] = useState("");
  const [projectFilter, setProjectFilter] = useState(
    selectedProjectFilter || "All",
  );
  const [ownerFilter, setOwnerFilter] = useState("All");
  const [packagingWorkflow, setPackagingWorkflow] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newWfName, setNewWfName] = useState("");
  const [newWfProject, setNewWfProject] = useState("Manufacturing");
  const [newWfDesc, setNewWfDesc] = useState("");

  useEffect(() => {
    if (selectedProjectFilter) {
      setProjectFilter(selectedProjectFilter);
    }
  }, [selectedProjectFilter]);

  useEffect(() => {
    if (createWorkflowRequest > 0) {
      setShowCreateModal(true);
      onWorkflowCreateRequestHandled();
    }
  }, [createWorkflowRequest, onWorkflowCreateRequestHandled]);

  const ownedCount = workflows.filter((w) => w.owner === "demo").length;
  const modifiedTodayCount = workflows.filter((w) => w.modifiedToday).length;

  const filteredWorkflows = useMemo(() => {
    return workflows.filter((w) => {
      const matchesSearch =
        w.name.toLowerCase().includes(search.toLowerCase()) ||
        w.project.toLowerCase().includes(search.toLowerCase()) ||
        w.description.toLowerCase().includes(search.toLowerCase());
      const matchesProj =
        projectFilter === "All" || w.project === projectFilter;
      const matchesOwner = ownerFilter === "All" || w.owner === ownerFilter;
      return matchesSearch && matchesProj && matchesOwner;
    });
  }, [workflows, search, projectFilter, ownerFilter]);

  const handleCreateWorkflow = (e) => {
    e.preventDefault();
    if (!newWfName.trim()) return;
    onAddWorkflow({
      id: `wf-${Date.now()}`,
      name: newWfName.trim(),
      project: newWfProject,
      owner: "demo",
      dateCreated: "December 15, 2026 at 05:16 PM",
      modifiedToday: true,
      status: "Draft",
      version: "v1.0.0",
      steps: 4,
      description:
        newWfDesc.trim() ||
        "Custom workflow created in JKAIVerse AI Platform Orchestrate.",
    });
    setNewWfName("");
    setNewWfDesc("");
    setShowCreateModal(false);
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Workflows
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Build, manage and deploy your workflows
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => onRefresh?.()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800"
          >
            <Plus className="w-3.5 h-3.5" />
            Create Workflow
          </button>
        </div>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <FolderKanban className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {projectsCount}
            </div>
            <div className="text-xs text-slate-500">Total Projects</div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <Workflow className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {workflows.length}
            </div>
            <div className="text-xs text-slate-500">Total workflows</div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <UserCheck className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {ownedCount}
            </div>
            <div className="text-xs text-slate-500">Workflows you own</div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {modifiedTodayCount}
            </div>
            <div className="text-xs text-slate-500">Modified today</div>
          </div>
        </div>
      </div>

      {/* Inventory Controls + Table */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Your Workflows
            </h2>
            <div className="text-xs text-slate-500">
              {filteredWorkflows.length} of {workflows.length} shown
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setProjectFilter("All");
                setOwnerFilter("All");
                setSearch("");
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold border ${
                projectFilter === "All" && ownerFilter === "All" && !search
                  ? "bg-slate-900 text-white border-slate-900"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              All ({workflows.length})
            </button>

            <select
              value={projectFilter}
              onChange={(e) => setProjectFilter(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700"
            >
              <option value="All">Project: All</option>
              <option value="ITSM_Ops">ITSM_Ops</option>
              <option value="BFSI">BFSI</option>
              <option value="Manufacturing">Manufacturing</option>
              <option value="dipa">dipa</option>
              <option value="Health_Risk_Project">Health_Risk_Project</option>
            </select>

            <select
              value={ownerFilter}
              onChange={(e) => setOwnerFilter(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700"
            >
              <option value="All">Owner: All</option>
              <option value="demo">demo</option>
              <option value="aizendev">aizendev</option>
            </select>

            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search workflows..."
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs text-slate-900 w-48 focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-xs font-semibold text-slate-600">
                <th className="py-3 px-4 w-10">
                  <input
                    type="checkbox"
                    className="rounded border-slate-300"
                    aria-label="Select all"
                  />
                </th>
                <th className="py-3 px-4">Workflows</th>
                <th className="py-3 px-4">Project</th>
                <th className="py-3 px-4">Owner</th>
                <th className="py-3 px-4">Date Created</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {filteredWorkflows.length === 0 ? (
                <tr>
                  <td
                    colSpan="6"
                    className="px-4 py-8 text-center text-sm text-slate-500"
                  >
                    No workflows yet. Create your first workflow to get started.
                  </td>
                </tr>
              ) : (
                filteredWorkflows.map((wf) => (
                  <tr
                    key={wf.id}
                    className="hover:bg-slate-50/80 transition-colors"
                  >
                    <td className="py-3.5 px-4">
                      <input
                        type="checkbox"
                        className="rounded border-slate-300"
                        aria-label={wf.name}
                      />
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="font-semibold text-slate-900">
                        {wf.name}
                      </div>
                      <div className="text-[11px] text-slate-500 mt-0.5 line-clamp-1">
                        {wf.description}
                      </div>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 font-medium">
                        <FolderKanban className="w-3.5 h-3.5 text-slate-500" />
                        {wf.project}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-medium">
                        {wf.owner}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-slate-600 whitespace-nowrap">
                      {wf.dateCreated}
                    </td>
                    <td className="py-3.5 px-4 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => setPackagingWorkflow(wf)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 bg-white text-slate-700 font-semibold hover:border-indigo-300 hover:text-indigo-700"
                        >
                          <Info className="w-3.5 h-3.5" />
                          Info / Package
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            onNotify(
                              `${wf.name} (${wf.version}) — Status: ${wf.status} • ${wf.steps} pipeline nodes`,
                            )
                          }
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 bg-white text-slate-700 font-semibold hover:bg-slate-50"
                        >
                          <Activity className="w-3.5 h-3.5 text-emerald-600" />
                          Status
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create Workflow Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleCreateWorkflow}
            className="bg-white border border-slate-200 rounded-2xl shadow-xl w-full max-w-md p-6 space-y-4 text-xs"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">
                Create Workflow
              </h3>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="p-1 rounded-lg text-slate-400 hover:text-slate-700"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Workflow Name
              </label>
              <input
                type="text"
                required
                value={newWfName}
                onChange={(e) => setNewWfName(e.target.value)}
                placeholder="e.g., plant_quality_deviation_triage"
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-slate-900"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Project
              </label>
              <select
                value={newWfProject}
                onChange={(e) => setNewWfProject(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-slate-900"
              >
                <option value="Manufacturing">Manufacturing</option>
                <option value="ITSM_Ops">ITSM_Ops</option>
                <option value="BFSI">BFSI</option>
                <option value="dipa">dipa</option>
                <option value="Health_Risk_Project">Health_Risk_Project</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Description
              </label>
              <textarea
                rows={3}
                value={newWfDesc}
                onChange={(e) => setNewWfDesc(e.target.value)}
                placeholder="Describe workflow execution steps and inputs..."
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-slate-900"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-slate-900 text-white font-semibold hover:bg-slate-800"
              >
                Create
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Package Workflow 6-Step Modal */}
      {packagingWorkflow && (
        <PackageWorkflowModal
          workflow={packagingWorkflow}
          onClose={() => setPackagingWorkflow(null)}
          onRegisterPackage={(pkg) =>
            onNotify(
              `Registered workflow package "${pkg.packageId}" (${pkg.version}) for ${pkg.workflowName}.`,
            )
          }
        />
      )}
    </div>
  );
}

// ============================================================================
// 4. AGENTS & 8-STEP FORGE BUILDER WIZARD
// ============================================================================

function ForgeBuilderWizard({ onClose, onCreateAgent }) {
  const [step, setStep] = useState(1);
  const [workflowName, setWorkflowName] = useState("my_workflow");
  const [project, setProject] = useState("Workflows");
  const [initMode, setInitMode] = useState("Create BID");
  const [advancedView, setAdvancedView] = useState(false);

  // Step 2/3 BID State
  const [bidPrompt, setBidPrompt] = useState(
    "When a manufacturing line reports a quality deviation or sensor alert, extract structured fault parameters, check SOP thresholds, draft an investigation summary, and route for operator sign-off.",
  );
  const [bidJson, setBidJson] = useState(
    JSON.stringify(
      {
        workflow_name: "my_workflow",
        domain: "manufacturing_ops",
        actors: [
          "deviation_extractor",
          "sop_policy_checker",
          "capa_memo_drafter",
        ],
        hitl_escalation: { required_before_write: true, sla_minutes: 30 },
      },
      null,
      2,
    ),
  );

  // Step 4/5/6/7 Builder State
  const [selectedTools, setSelectedTools] = useState([
    "Apache Tika",
    "1Password",
  ]);
  const [skillName, setSkillName] = useState(
    "operational_deviation_triage_skill",
  );
  const [workers, setWorkers] = useState([
    { id: "w-1", name: "deviation_fact_extractor", role: "content_analyzer" },
    { id: "w-2", name: "escalation_notice_drafter", role: "content_generator" },
  ]);
  const [orchestratorEnabled, setOrchestratorEnabled] = useState(false);
  const [joinStrategy, setJoinStrategy] = useState("CRITICAL_PATH");

  const forgeSteps = [
    { num: 1, title: "Start" },
    { num: 2, title: "Create BID" },
    { num: 3, title: "Review BID" },
    { num: 4, title: "Tool registries" },
    { num: 5, title: "Skill" },
    { num: 6, title: "Workers" },
    { num: 7, title: "Orchestrator" },
    { num: 8, title: "Review & save" },
  ];

  const projectsList = [
    { name: "assist_agent", meta: "" },
    { name: "Workflows", meta: "default" },
    { name: "health_risk_prediction", meta: "" },
    { name: "demo", meta: "proj_0x1jdfh7a" },
    { name: "Manufacturing", meta: "proj_3vzl37qi7" },
  ];

  const addWorker = () => {
    const idx = workers.length + 1;
    setWorkers((prev) => [
      ...prev,
      {
        id: `w-${Date.now()}`,
        name: `specialist_worker_${idx}`,
        role: idx % 2 === 0 ? "content_generator" : "content_analyzer",
      },
    ]);
  };

  const handleFinishForge = () => {
    onCreateAgent({
      id: `ag-forge-${Date.now()}`,
      name: `${workflowName}_orchestrator_agent`,
      type: "content_generator",
      project: project === "Workflows" ? "Manufacturing" : project,
      createdAt: "December 15, 2026 at 05:16 PM",
      updatedAt: "December 15, 2026 at 05:16 PM",
      modifiedToday: true,
      model: "nit_llama",
      description: `Forged multi-agent workflow (${workflowName}) with ${workers.length} worker(s) and skill "${skillName}".`,
    });
    onClose();
  };

  return (
    <div className="space-y-5">
      {/* Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onClose}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back
          </button>
          <div>
            <h1 className="text-xl font-bold text-slate-900">Forge Builder</h1>
            <p className="text-xs text-slate-500">
              Multi-agent workflow templates
            </p>
          </div>
        </div>
      </div>

      {/* Workflow Status Strip */}
      <div className="rounded-xl border border-slate-200 bg-white px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="text-sm font-bold text-slate-900">Workflow</div>
          <div className="text-xs font-mono text-slate-500">
            {workflowName || "my_workflow"}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`ui-badge ${
              workers.length > 0 ? "ui-badge--success" : "ui-badge--danger"
            }`}
          >
            {workers.length > 0 ? (
              <Check className="w-3.5 h-3.5" />
            ) : (
              <X className="w-3.5 h-3.5" />
            )}
            {workers.length} workers
          </span>

          <button
            type="button"
            onClick={() => setOrchestratorEnabled((v) => !v)}
            className={`ui-badge ${
              orchestratorEnabled ? "ui-badge--success" : "ui-badge--danger"
            }`}
          >
            {orchestratorEnabled ? (
              <Check className="w-3.5 h-3.5" />
            ) : (
              <X className="w-3.5 h-3.5" />
            )}
            orchestrator
          </button>

          <button
            type="button"
            onClick={() => setAdvancedView((v) => !v)}
            className={`px-3 py-1 rounded-lg border text-xs font-semibold transition-colors ${
              advancedView
                ? "bg-indigo-600 text-white border-indigo-600"
                : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
            }`}
          >
            Advanced view
          </button>
        </div>
      </div>

      {/* Stepper + Active Stage Card */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left 8-Step List (3 cols) */}
        <div className="lg:col-span-3 rounded-xl border border-slate-200 bg-white p-4 flex flex-col justify-between">
          <div className="space-y-3">
            {forgeSteps.map((s) => {
              const active = s.num === step;
              const done = s.num < step;
              const needsBadge = s.num === 6 || s.num === 7;
              return (
                <button
                  key={s.num}
                  type="button"
                  onClick={() => setStep(s.num)}
                  className={`w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-left text-xs transition-colors ${
                    active
                      ? "bg-indigo-50/70 font-bold text-slate-900"
                      : "text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <span
                      className={`w-6 h-6 rounded-full flex items-center justify-center text-[11px] font-bold ${
                        active
                          ? "bg-indigo-600 text-white"
                          : done
                            ? "bg-emerald-100 text-emerald-700"
                            : "bg-slate-100 text-slate-500"
                      }`}
                    >
                      {s.num}
                    </span>
                    <span>{s.title}</span>
                  </div>
                  {needsBadge && (
                    <span
                      className="w-2 h-2 rounded-full bg-amber-400"
                      title="Configuration check"
                    />
                  )}
                </button>
              );
            })}
          </div>

          <div className="pt-4 mt-6 border-t border-slate-100">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-700 mb-1.5">
              <span>Progress</span>
              <span>{step}/8</span>
            </div>
            <div className="w-full h-1.5 rounded-full bg-slate-100 overflow-hidden">
              <div
                className="h-full bg-slate-900 transition-all duration-200"
                style={{ width: `${(step / 8) * 100}%` }}
              />
            </div>
          </div>
        </div>

        {/* Right Stage Panel (9 cols) */}
        <div className="lg:col-span-9 rounded-xl border border-slate-200 bg-white p-6 space-y-5 text-xs">
          {step === 1 && (
            <div className="space-y-5">
              <h2 className="text-base font-bold text-slate-900">Start</h2>

              <div>
                <label className="block font-semibold text-slate-800 mb-1.5">
                  Workflow name
                </label>
                <input
                  type="text"
                  value={workflowName}
                  onChange={(e) => setWorkflowName(e.target.value)}
                  className="w-full max-w-md px-3 py-2 rounded-lg border border-slate-300 text-slate-900 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-800 mb-1.5">
                  Project
                </label>
                <div className="relative max-w-md mb-2">
                  <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    placeholder="Search projects..."
                    className="w-full pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 text-xs"
                  />
                </div>
                <div className="border border-slate-200 rounded-xl divide-y divide-slate-100 overflow-hidden">
                  {projectsList.map((p) => (
                    <label
                      key={p.name}
                      className={`flex items-center justify-between px-4 py-2.5 cursor-pointer transition-colors ${
                        project === p.name
                          ? "bg-indigo-50/70"
                          : "hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex items-center gap-2.5">
                        <input
                          type="radio"
                          name="forgeProject"
                          checked={project === p.name}
                          onChange={() => setProject(p.name)}
                          className="text-indigo-600 focus:ring-indigo-500"
                        />
                        <span className="font-medium text-slate-900">
                          {p.name}
                        </span>
                      </div>
                      {p.meta && (
                        <span className="font-mono text-[11px] text-slate-400">
                          {p.meta}
                        </span>
                      )}
                    </label>
                  ))}
                </div>
              </div>

              <div>
                <div className="font-semibold text-slate-800 mb-2.5">
                  How do you want to start?
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  {[
                    {
                      id: "Create BID",
                      title: "Create BID",
                      desc: "Chat with the guided designer to produce a Builder Intake Document.",
                    },
                    {
                      id: "Import BID",
                      title: "Import BID",
                      desc: "Already have a Builder Intake JSON file? Load it directly.",
                    },
                    {
                      id: "Create individual agents",
                      title: "Create individual agents",
                      desc: "Skip the BID entirely — add workers and an orchestrator by hand.",
                    },
                  ].map((mode) => (
                    <button
                      key={mode.id}
                      type="button"
                      onClick={() => setInitMode(mode.id)}
                      className={`text-left p-4 rounded-xl border transition-all ${
                        initMode === mode.id
                          ? "border-indigo-500 bg-indigo-50/40 ring-1 ring-indigo-500"
                          : "border-slate-200 hover:bg-slate-50"
                      }`}
                    >
                      <div className="font-bold text-slate-900 mb-1">
                        {mode.title}
                      </div>
                      <div className="text-[11px] text-slate-500 leading-relaxed">
                        {mode.desc}
                      </div>
                    </button>
                  ))}
                </div>
              </div>

              {advancedView && (
                <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="font-bold text-slate-800">
                    Advanced View — Graph Join Semantics
                  </div>
                  <select
                    value={joinStrategy}
                    onChange={(e) => setJoinStrategy(e.target.value)}
                    className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs"
                  >
                    <option value="CRITICAL_PATH">CRITICAL_PATH</option>
                    <option value="ALL_WORKERS">ALL_WORKERS</option>
                    <option value="QUORUM">QUORUM</option>
                  </select>
                </div>
              )}
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <h2 className="text-base font-bold text-slate-900">
                Create BID (Builder Intake Document)
              </h2>
              <p className="text-slate-500">
                Describe the SOP or operational workflow in natural language so
                the designer can structure workers, schemas, and escalation
                gates.
              </p>
              <textarea
                rows={4}
                value={bidPrompt}
                onChange={(e) => setBidPrompt(e.target.value)}
                className="w-full p-3 rounded-xl border border-slate-300 text-slate-900"
              />
              <button
                type="button"
                onClick={() => {
                  setBidJson(
                    JSON.stringify(
                      {
                        workflow_name: workflowName,
                        project,
                        mode: initMode,
                        generated_from_prompt: bidPrompt,
                        workers_recommended: 2,
                      },
                      null,
                      2,
                    ),
                  );
                  setStep(3);
                }}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold hover:bg-indigo-700"
              >
                <Sparkles className="w-3.5 h-3.5" />
                Synthesize BID &amp; Review
              </button>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-3">
              <h2 className="text-base font-bold text-slate-900">Review BID</h2>
              <textarea
                rows={9}
                value={bidJson}
                onChange={(e) => setBidJson(e.target.value)}
                className="w-full p-3.5 rounded-xl bg-slate-900 text-emerald-300 font-mono text-[11px]"
              />
            </div>
          )}

          {step === 4 && (
            <div className="space-y-3">
              <h2 className="text-base font-bold text-slate-900">
                Tool registries
              </h2>
              <p className="text-slate-500">
                Attach OpenAPI connectors, MCP tools, or functions available to
                workers.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {[
                  "Apache Tika",
                  "1Password",
                  "Amazon SES",
                  "Custom Plant REST API",
                ].map((tool) => {
                  const active = selectedTools.includes(tool);
                  return (
                    <label
                      key={tool}
                      className={`flex items-center gap-2.5 p-3 rounded-xl border cursor-pointer ${
                        active
                          ? "border-indigo-500 bg-indigo-50/40"
                          : "border-slate-200"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={active}
                        onChange={() =>
                          setSelectedTools((prev) =>
                            prev.includes(tool)
                              ? prev.filter((t) => t !== tool)
                              : [...prev, tool],
                          )
                        }
                      />
                      <span className="font-semibold text-slate-800">
                        {tool}
                      </span>
                    </label>
                  );
                })}
              </div>
            </div>
          )}

          {step === 5 && (
            <div className="space-y-3">
              <h2 className="text-base font-bold text-slate-900">Skill</h2>
              <label className="block font-semibold text-slate-700 mb-1">
                Skill Descriptor Name
              </label>
              <input
                type="text"
                value={skillName}
                onChange={(e) => setSkillName(e.target.value)}
                className="w-full max-w-md px-3 py-2 rounded-lg border border-slate-300 font-mono"
              />
            </div>
          )}

          {step === 6 && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900">
                  Workers ({workers.length} configured)
                </h2>
                <button
                  type="button"
                  onClick={addWorker}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-900 text-white font-semibold"
                >
                  <Plus className="w-3.5 h-3.5" />
                  Add Worker
                </button>
              </div>
              <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl">
                {workers.map((w) => (
                  <div
                    key={w.id}
                    className="flex items-center justify-between px-4 py-2.5"
                  >
                    <span className="font-mono font-semibold text-slate-900">
                      {w.name}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-medium">
                      {w.role}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {step === 7 && (
            <div className="space-y-3">
              <h2 className="text-base font-bold text-slate-900">
                Orchestrator
              </h2>
              <p className="text-slate-500">
                Enable the coordinator orchestrator to sequence worker outputs,
                enforce schemas, and handle escalation routing.
              </p>
              <label className="inline-flex items-center gap-2.5 p-3 rounded-xl border border-slate-200 cursor-pointer">
                <input
                  type="checkbox"
                  checked={orchestratorEnabled}
                  onChange={(e) => setOrchestratorEnabled(e.target.checked)}
                />
                <span className="font-semibold text-slate-900">
                  Enable Workflow Orchestrator ({joinStrategy})
                </span>
              </label>
            </div>
          )}

          {step === 8 && (
            <div className="space-y-3">
              <h2 className="text-base font-bold text-slate-900">
                Review &amp; save
              </h2>
              <div className="rounded-xl border border-slate-200 p-4 bg-slate-50 space-y-2">
                <div>
                  <strong>Workflow:</strong>{" "}
                  <span className="font-mono">{workflowName}</span>
                </div>
                <div>
                  <strong>Project:</strong> {project}
                </div>
                <div>
                  <strong>Workers:</strong> {workers.length} (
                  {workers.map((w) => w.name).join(", ")})
                </div>
                <div>
                  <strong>Orchestrator:</strong>{" "}
                  {orchestratorEnabled ? "Enabled" : "Disabled"}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Bottom Wizard Navigation Bar */}
      <div className="rounded-xl border border-slate-200 bg-white px-5 py-3 flex items-center justify-between text-xs">
        <div className="font-semibold text-slate-600">Progress {step}/8</div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={step === 1}
            onClick={() => setStep((s) => Math.max(1, s - 1))}
            className="inline-flex items-center gap-1 px-3.5 py-2 rounded-lg border border-slate-200 text-slate-700 font-semibold disabled:opacity-40"
          >
            <ChevronLeft className="w-3.5 h-3.5" />
            Previous
          </button>
          {step < 8 ? (
            <button
              type="button"
              onClick={() => setStep((s) => Math.min(8, s + 1))}
              className="inline-flex items-center gap-1 px-4 py-2 rounded-lg bg-slate-900 text-white font-semibold hover:bg-slate-800"
            >
              <span>Next Step</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          ) : (
            <button
              type="button"
              onClick={handleFinishForge}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold hover:bg-indigo-700"
            >
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>Save &amp; Create Agent</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function AgentsView({
  agents,
  projectsCount,
  onAddAgent,
  onRefresh,
  onNotify,
}) {
  const [search, setSearch] = useState("");
  const [projectFilter, setProjectFilter] = useState("All");
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showForgeWizard, setShowForgeWizard] = useState(false);

  const modifiedTodayCount = agents.filter((a) => a.modifiedToday).length;

  const filteredAgents = useMemo(() => {
    return agents.filter((ag) => {
      const matchesSearch =
        ag.name.toLowerCase().includes(search.toLowerCase()) ||
        ag.description.toLowerCase().includes(search.toLowerCase()) ||
        ag.type.toLowerCase().includes(search.toLowerCase());
      const matchesProj =
        projectFilter === "All" || ag.project === projectFilter;
      return matchesSearch && matchesProj;
    });
  }, [agents, search, projectFilter]);

  if (showForgeWizard) {
    return (
      <ForgeBuilderWizard
        onClose={() => setShowForgeWizard(false)}
        onCreateAgent={(newAg) => {
          onAddAgent(newAg);
          onNotify(
            `Forged and added agent "${newAg.name}" to Agents registry.`,
          );
        }}
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Agents
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Build, manage and deploy your AI agents
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => onRefresh?.()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800"
          >
            <Plus className="w-3.5 h-3.5" />
            Create Agent
          </button>
        </div>
      </div>

      {/* KPI Cards (16 Total Projects, 33 Total Agents, 0 Modified today) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <FolderKanban className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {projectsCount}
            </div>
            <div className="text-xs text-slate-500">Total Projects</div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {agents.length}
            </div>
            <div className="text-xs text-slate-500">Total Agents</div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {modifiedTodayCount}
            </div>
            <div className="text-xs text-slate-500">Modified today</div>
          </div>
        </div>
      </div>

      {/* Your Agents Table */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Your Agents
            </h2>
            <div className="text-xs text-slate-500">
              {filteredAgents.length} of {agents.length} shown
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setProjectFilter("All");
                setSearch("");
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold border ${
                projectFilter === "All" && !search
                  ? "bg-slate-900 text-white border-slate-900"
                  : "bg-white text-slate-700 border-slate-200"
              }`}
            >
              All ({agents.length})
            </button>

            <select
              value={projectFilter}
              onChange={(e) => setProjectFilter(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700"
            >
              <option value="All">Project: All</option>
              <option value="BFSI">BFSI</option>
              <option value="ITSM_Ops">ITSM_Ops</option>
              <option value="Manufacturing">Manufacturing</option>
            </select>

            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search agents..."
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs w-48 focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-xs font-semibold text-slate-600">
                <th className="py-3 px-4 w-10">
                  <input
                    type="checkbox"
                    className="rounded border-slate-300"
                    aria-label="Select all"
                  />
                </th>
                <th className="py-3 px-4">Agent Name</th>
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Description</th>
                <th className="py-3 px-4">Project</th>
                <th className="py-3 px-4">Created At</th>
                <th className="py-3 px-4">Updated At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {filteredAgents.map((ag) => (
                <tr key={ag.id} className="hover:bg-slate-50/80">
                  <td className="py-3.5 px-4">
                    <input
                      type="checkbox"
                      className="rounded border-slate-300"
                      aria-label={ag.name}
                    />
                  </td>
                  <td className="py-3.5 px-4 font-semibold text-slate-900 whitespace-nowrap">
                    {ag.name}
                  </td>
                  <td className="py-3.5 px-4 whitespace-nowrap">
                    <span
                      className={`px-2 py-1 rounded-md font-mono text-[11px] font-medium ${
                        ag.type === "content_generator"
                          ? "bg-indigo-50 text-indigo-700 border border-indigo-200"
                          : "bg-sky-50 text-sky-700 border border-sky-200"
                      }`}
                    >
                      {ag.type}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-slate-600 max-w-md leading-relaxed">
                    {ag.description}
                  </td>
                  <td className="py-3.5 px-4 whitespace-nowrap">
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 font-medium">
                      <FolderKanban className="w-3.5 h-3.5 text-slate-500" />
                      {ag.project}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-slate-600 whitespace-nowrap">
                    {ag.createdAt}
                  </td>
                  <td className="py-3.5 px-4 text-slate-600 whitespace-nowrap">
                    {ag.updatedAt}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* New Agent Creation Modal (4 Modes) */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white border border-slate-200 rounded-2xl shadow-xl w-full max-w-2xl p-6 space-y-5">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-lg font-bold text-slate-900">New Agent</h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Choose how you&apos;d like to create your new Agent
                </p>
              </div>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 text-xs">
              <button
                type="button"
                onClick={() => {
                  onAddAgent({
                    id: `ag-${Date.now()}`,
                    name: `custom_analyzer_${agents.length + 1}`,
                    type: "content_analyzer",
                    project: "Manufacturing",
                    createdAt: "December 15, 2026 at 05:16 PM",
                    updatedAt: "December 15, 2026 at 05:16 PM",
                    modifiedToday: true,
                    model: "aizen_llama",
                    description:
                      "Standalone deterministic content analyzer created from scratch.",
                  });
                  setShowCreateModal(false);
                  onNotify("Created standalone New Agent.");
                }}
                className="text-left p-4 rounded-xl border border-slate-200 hover:border-indigo-400 hover:bg-indigo-50/30 transition-all"
              >
                <Plus className="w-4 h-4 text-slate-700 mb-2.5" />
                <div className="font-bold text-slate-900">New Agent</div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Start from scratch
                </div>
              </button>

              <button
                type="button"
                onClick={() => {
                  const base = agents[0];
                  onAddAgent({
                    ...base,
                    id: `ag-dup-${Date.now()}`,
                    name: `${base.name}_copy`,
                    createdAt: "December 15, 2026 at 05:16 PM",
                    updatedAt: "December 15, 2026 at 05:16 PM",
                    modifiedToday: true,
                  });
                  setShowCreateModal(false);
                  onNotify(`Duplicated existing agent "${base.name}".`);
                }}
                className="text-left p-4 rounded-xl border border-slate-200 hover:border-indigo-400 hover:bg-indigo-50/30 transition-all"
              >
                <Copy className="w-4 h-4 text-slate-700 mb-2.5" />
                <div className="font-bold text-slate-900">Duplicate agent</div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Copy an existing agent configuration
                </div>
              </button>

              <button
                type="button"
                onClick={() => {
                  onAddAgent({
                    id: `ag-json-${Date.now()}`,
                    name: "json_imported_extractor",
                    type: "content_analyzer",
                    project: "ITSM_Ops",
                    createdAt: "December 15, 2026 at 05:16 PM",
                    updatedAt: "December 15, 2026 at 05:16 PM",
                    modifiedToday: true,
                    model: "aizen_huggingface_finetuned",
                    description:
                      "Agent definition imported from JSON manifest.",
                  });
                  setShowCreateModal(false);
                  onNotify("Imported agent from JSON manifest.");
                }}
                className="text-left p-4 rounded-xl border border-slate-200 hover:border-indigo-400 hover:bg-indigo-50/30 transition-all"
              >
                <Upload className="w-4 h-4 text-slate-700 mb-2.5" />
                <div className="font-bold text-slate-900">Upload JSON</div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Import an Agent from a JSON file
                </div>
              </button>

              <button
                type="button"
                onClick={() => {
                  setShowCreateModal(false);
                  setShowForgeWizard(true);
                }}
                className="text-left p-4 rounded-xl border border-slate-200 hover:border-indigo-400 hover:bg-indigo-50/30 transition-all"
              >
                <Layers className="w-4 h-4 text-indigo-600 mb-2.5" />
                <div className="font-bold text-slate-900">Forge Builder</div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Multi-agent framework — workers, orchestrator, and workflow
                  package
                </div>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ============================================================================
// 5. LLM CONFIGURATIONS VIEW
// ============================================================================

function LlmConfigurationsView({ llms, onAddLlm, onRefresh, onNotify }) {
  const [search, setSearch] = useState("");
  const [scope, setScope] = useState("All");
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [sourceType, setSourceType] = useState("aizen");
  const [modelName, setModelName] = useState("nit_v3_model");
  const [version, setVersion] = useState("1");

  const embeddingCount = llms.filter((l) => l.modelType === "embedding").length;
  const aizenModelCount = llms.filter((l) => l.sourceType === "aizen").length;

  const filtered = useMemo(() => {
    return llms.filter((l) => {
      const matchesSearch =
        l.name.toLowerCase().includes(search.toLowerCase()) ||
        l.modelName.toLowerCase().includes(search.toLowerCase()) ||
        l.sourceType.toLowerCase().includes(search.toLowerCase());
      const matchesScope = scope === "All" || l.project === scope;
      return matchesSearch && matchesScope;
    });
  }, [llms, search, scope]);

  const handleCreate = (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    onAddLlm({
      id: `llm-${Date.now()}`,
      name: name.trim(),
      project: "Workflows",
      modelType: "llm",
      sourceType,
      modelName: modelName.trim(),
      modelVersion: version.trim() || "-",
      endpoint: "http://107.215.217.235:8000/v1",
      temperature: 0.2,
    });
    setName("");
    setShowCreate(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            LLM Configurations
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Manage and configure your LLM models
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => onRefresh?.()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setShowCreate(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800"
          >
            <Plus className="w-3.5 h-3.5" />
            Create LLM
          </button>
        </div>
      </div>

      {/* Summary Cards (4 Total LLMs, 4 LLM Models, 0 Embedding Models, 2 Aizen Models) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <Cpu className="w-5 h-5 text-slate-600 mb-3" />
          <div className="text-2xl font-bold text-slate-900">{llms.length}</div>
          <div className="text-xs text-slate-500 mt-0.5">Total LLMs</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <FileText className="w-5 h-5 text-slate-600 mb-3" />
          <div className="text-2xl font-bold text-slate-900">
            {llms.filter((l) => l.modelType === "llm").length}
          </div>
          <div className="text-xs text-slate-500 mt-0.5">LLM Models</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <FileText className="w-5 h-5 text-slate-600 mb-3" />
          <div className="text-2xl font-bold text-slate-900">
            {embeddingCount}
          </div>
          <div className="text-xs text-slate-500 mt-0.5">Embedding Models</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <Settings className="w-5 h-5 text-slate-600 mb-3" />
          <div className="text-2xl font-bold text-slate-900">
            {aizenModelCount}
          </div>
          <div className="text-xs text-slate-500 mt-0.5">Aizen Models</div>
        </div>
      </div>

      {/* Your LLMs Table */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Your LLMs
            </h2>
            <div className="text-xs text-slate-500">
              {filtered.length} of {llms.length} shown
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setScope("All")}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold border ${
                scope === "All"
                  ? "bg-slate-900 text-white border-slate-900"
                  : "bg-white text-slate-700 border-slate-200"
              }`}
            >
              All ({llms.length})
            </button>
            <button
              type="button"
              onClick={() =>
                setScope(scope === "Workflows" ? "All" : "Workflows")
              }
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border ${
                scope === "Workflows"
                  ? "bg-indigo-50 text-indigo-700 border-indigo-200"
                  : "bg-white text-slate-700 border-slate-200"
              }`}
            >
              <FolderKanban className="w-3.5 h-3.5" />
              Project
            </button>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search LLMs..."
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs w-48 focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-xs font-semibold text-slate-600">
                <th className="py-3 px-4">LLM Name</th>
                <th className="py-3 px-4">Project</th>
                <th className="py-3 px-4">Model Type</th>
                <th className="py-3 px-4">Source Type</th>
                <th className="py-3 px-4">Model Name</th>
                <th className="py-3 px-4">Model Version</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {filtered.map((item) => (
                <tr
                  key={item.id}
                  onClick={() =>
                    onNotify(
                      `${item.name} • Endpoint: ${item.endpoint} • Temp: ${item.temperature}`,
                    )
                  }
                  className="hover:bg-slate-50/80 cursor-pointer"
                >
                  <td className="py-3.5 px-4 font-semibold text-slate-900">
                    {item.name}
                  </td>
                  <td className="py-3.5 px-4 text-slate-600">{item.project}</td>
                  <td className="py-3.5 px-4 text-slate-600">
                    {item.modelType}
                  </td>
                  <td className="py-3.5 px-4 text-slate-700 font-medium">
                    {item.sourceType}
                  </td>
                  <td className="py-3.5 px-4 font-mono text-[11px] text-slate-800">
                    {item.modelName}
                  </td>
                  <td className="py-3.5 px-4 text-slate-700">
                    {item.modelVersion}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {showCreate && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleCreate}
            className="bg-white border border-slate-200 rounded-2xl shadow-xl w-full max-w-md p-6 space-y-4 text-xs"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">
                Create LLM Configuration
              </h3>
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="p-1 rounded-lg text-slate-400 hover:text-slate-700"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                LLM Alias Name
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., manufacturing_llama_v3"
                className="w-full px-3 py-2 rounded-lg border border-slate-300"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Source Type
              </label>
              <select
                value={sourceType}
                onChange={(e) => setSourceType(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white"
              >
                <option value="aizen">aizen</option>
                <option value="huggingface">huggingface</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Model Name
              </label>
              <input
                type="text"
                required
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 font-mono"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Model Version
              </label>
              <input
                type="text"
                value={version}
                onChange={(e) => setVersion(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-slate-900 text-white font-semibold"
              >
                Save LLM
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

// ============================================================================
// 6. OPENAPI REGISTRY VIEW
// ============================================================================

function OpenApiRegistryView({ specs, onRegisterSpec, onRefresh, onNotify }) {
  const [category, setCategory] = useState("All");
  const [subcategory, setSubcategory] = useState("All");
  const [owner, setOwner] = useState("All");
  const [search, setSearch] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [provider, setProvider] = useState("");
  const [newCat, setNewCat] = useState("Industrial");
  const [newSubcat, setNewSubcat] = useState("MES / ERP");

  const totalSpecsCount = specs.length;

  const filteredSpecs = useMemo(() => {
    return specs.filter((s) => {
      const mCat = category === "All" || s.category === category;
      const mSub = subcategory === "All" || s.subcategory === subcategory;
      const mOwn = owner === "All" || s.owner === owner;
      const mSearch =
        s.provider.toLowerCase().includes(search.toLowerCase()) ||
        s.category.toLowerCase().includes(search.toLowerCase()) ||
        s.subcategory.toLowerCase().includes(search.toLowerCase());
      return mCat && mSub && mOwn && mSearch;
    });
  }, [specs, category, subcategory, owner, search]);

  const handleRegister = (e) => {
    e.preventDefault();
    if (!provider.trim()) return;
    onRegisterSpec({
      id: `api-${Date.now()}`,
      provider: provider.trim(),
      category: newCat,
      subcategory: newSubcat,
      owner: "demo",
      dateCreated: "December 15, 2026 at 05:16 PM",
      version: "3.1.0",
      endpoints: 9,
    });
    setProvider("");
    setShowModal(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            OpenAPI Registry
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Browse system OpenAPI specs and register custom OpenAPI
            specification files
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => onRefresh?.()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800"
          >
            <Plus className="w-3.5 h-3.5" />
            Register OpenAPI Spec
          </button>
        </div>
      </div>

      {/* KPI Card (269 Total OpenAPI specs) */}
      <div className="max-w-xs rounded-xl border border-slate-200 bg-white p-5">
        <FileCode2 className="w-5 h-5 text-slate-600 mb-3" />
        <div className="text-2xl font-bold text-slate-900">
          {totalSpecsCount}
        </div>
        <div className="text-xs text-slate-500 mt-0.5">Total OpenAPI specs</div>
      </div>

      {/* Registry Controls + Table */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              OpenAPI Registry
            </h2>
            <div className="text-xs text-slate-500">
              1–{filteredSpecs.length} of {totalSpecsCount} • page 1 of 11
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs text-slate-700"
            >
              <option value="All">All categories</option>
              <option value="Identity">Identity</option>
              <option value="Security">Security</option>
              <option value="Marketing">Marketing</option>
              <option value="Email">Email</option>
              <option value="E-commerce">E-commerce</option>
              <option value="Utility">Utility</option>
              <option value="Industrial">Industrial</option>
            </select>

            <select
              value={subcategory}
              onChange={(e) => setSubcategory(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs text-slate-700"
            >
              <option value="All">All subcategories</option>
              <option value="Secrets">Secrets</option>
              <option value="Threat Intel">Threat Intel</option>
              <option value="Email Marketing">Email Marketing</option>
              <option value="Transactional">Transactional</option>
              <option value="Marketplace">Marketplace</option>
              <option value="Document Parser">Document Parser</option>
              <option value="MES / ERP">MES / ERP</option>
            </select>

            <select
              value={owner}
              onChange={(e) => setOwner(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs text-slate-700"
            >
              <option value="All">All owners</option>
              <option value="system">system</option>
              <option value="demo">demo</option>
            </select>

            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search providers..."
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs w-48 focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-xs font-semibold text-slate-600">
                <th className="py-3 px-4">Provider</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Subcategory</th>
                <th className="py-3 px-4">Owner</th>
                <th className="py-3 px-4">Date Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {filteredSpecs.map((spec) => (
                <tr
                  key={spec.id}
                  onClick={() =>
                    onNotify(
                      `${spec.provider} (${spec.category} / ${spec.subcategory}) • Spec v${spec.version} • ${spec.endpoints} operations`,
                    )
                  }
                  className="hover:bg-slate-50/80 cursor-pointer"
                >
                  <td className="py-3.5 px-4 font-semibold text-slate-900">
                    {spec.provider}
                  </td>
                  <td className="py-3.5 px-4 text-slate-600">
                    {spec.category}
                  </td>
                  <td className="py-3.5 px-4 text-slate-600">
                    {spec.subcategory}
                  </td>
                  <td className="py-3.5 px-4">
                    <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-medium">
                      {spec.owner}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-slate-600">
                    {spec.dateCreated}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleRegister}
            className="bg-white border border-slate-200 rounded-2xl shadow-xl w-full max-w-md p-6 space-y-4 text-xs"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">
                Register OpenAPI Spec
              </h3>
              <button
                type="button"
                onClick={() => setShowModal(false)}
                className="p-1 rounded-lg text-slate-400 hover:text-slate-700"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Provider Name
              </label>
              <input
                type="text"
                required
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
                placeholder="e.g., SAP S/4HANA Quality API"
                className="w-full px-3 py-2 rounded-lg border border-slate-300"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">
                  Category
                </label>
                <input
                  type="text"
                  value={newCat}
                  onChange={(e) => setNewCat(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">
                  Subcategory
                </label>
                <input
                  type="text"
                  value={newSubcat}
                  onChange={(e) => setNewSubcat(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowModal(false)}
                className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-slate-900 text-white font-semibold"
              >
                Register
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

// ============================================================================
// 7. KNOWLEDGE BASES VIEW
// ============================================================================

function KnowledgeBasesView({
  kbs,
  projectsCount,
  onAddKb,
  onRefresh,
  onNotify,
}) {
  const [search, setSearch] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [kbName, setKbName] = useState("");
  const [kbProject, setKbProject] = useState("Manufacturing");
  const [docsCount, setDocsCount] = useState(48);

  const projectsWithKbCount = new Set(kbs.map((k) => k.project)).size;

  const filtered = useMemo(() => {
    return kbs.filter(
      (k) =>
        k.name.toLowerCase().includes(search.toLowerCase()) ||
        k.project.toLowerCase().includes(search.toLowerCase()),
    );
  }, [kbs, search]);

  const handleCreate = (e) => {
    e.preventDefault();
    if (!kbName.trim()) return;
    onAddKb({
      id: `kb-${Date.now()}`,
      name: kbName.trim(),
      project: kbProject,
      documents: Number(docsCount) || 25,
      lastModified: "2026-12-15 11:46:00+00:00",
      lastModifiedBy: "demo",
      chunkStrategy: "Semantic + Section (512 tokens)",
      parser: "Apache Tika",
    });
    setKbName("");
    setShowCreate(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Knowledge Bases
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Browse document knowledge bases across your projects
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => onRefresh?.()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setShowCreate(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800"
          >
            <Plus className="w-3.5 h-3.5" />
            Create Knowledge Base
          </button>
        </div>
      </div>

      {/* KPI Cards (16 Projects, 1 Knowledge Bases, 1 Projects with Knowledge Bases) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <FolderKanban className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {projectsCount}
            </div>
            <div className="text-xs text-slate-500">Projects</div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <Database className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {kbs.length}
            </div>
            <div className="text-xs text-slate-500">Knowledge Bases</div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {projectsWithKbCount}
            </div>
            <div className="text-xs text-slate-500">
              Projects with Knowledge Bases
            </div>
          </div>
        </div>
      </div>

      {/* All Knowledge Bases Table */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              All Knowledge Bases
            </h2>
            <div className="text-xs text-slate-500">
              {filtered.length} of {kbs.length} shown
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setSearch("")}
              className="px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-semibold"
            >
              All ({kbs.length})
            </button>
            <button
              type="button"
              onClick={() => setSearch("dipa")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700"
            >
              <FolderKanban className="w-3.5 h-3.5" />
              Project
            </button>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search Knowledge Bases..."
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs w-52 focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-xs font-semibold text-slate-600">
                <th className="py-3 px-4">Knowledge Base</th>
                <th className="py-3 px-4">Project</th>
                <th className="py-3 px-4">Documents</th>
                <th className="py-3 px-4">Last Modified</th>
                <th className="py-3 px-4">Last Modified By</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {filtered.map((kb) => (
                <tr key={kb.id} className="hover:bg-slate-50/80">
                  <td className="py-3.5 px-4 font-semibold text-slate-900">
                    {kb.name}
                  </td>
                  <td className="py-3.5 px-4">
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 font-medium">
                      <FolderKanban className="w-3.5 h-3.5 text-slate-500" />
                      {kb.project}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 font-semibold text-slate-800">
                    {kb.documents}
                  </td>
                  <td className="py-3.5 px-4 font-mono text-[11px] text-slate-600">
                    {kb.lastModified}
                  </td>
                  <td className="py-3.5 px-4 text-slate-500">
                    {kb.lastModifiedBy}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <button
                      type="button"
                      onClick={() =>
                        onNotify(
                          `${kb.name}: ${kb.documents} docs • Parser: ${kb.parser} • Chunking: ${kb.chunkStrategy}`,
                        )
                      }
                      className="px-2.5 py-1 rounded-lg border border-slate-200 bg-white text-slate-700 font-semibold hover:bg-slate-50"
                    >
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {showCreate && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleCreate}
            className="bg-white border border-slate-200 rounded-2xl shadow-xl w-full max-w-md p-6 space-y-4 text-xs"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">
                Create Knowledge Base
              </h3>
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="p-1 rounded-lg text-slate-400 hover:text-slate-700"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Knowledge Base Name
              </label>
              <input
                type="text"
                required
                value={kbName}
                onChange={(e) => setKbName(e.target.value)}
                placeholder="e.g., plant_sop_manuals"
                className="w-full px-3 py-2 rounded-lg border border-slate-300"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Project
              </label>
              <select
                value={kbProject}
                onChange={(e) => setKbProject(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white"
              >
                <option value="Manufacturing">Manufacturing</option>
                <option value="dipa">dipa</option>
                <option value="ITSM_Ops">ITSM_Ops</option>
                <option value="BFSI">BFSI</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Initial Documents
              </label>
              <input
                type="number"
                min={1}
                value={docsCount}
                onChange={(e) => setDocsCount(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-slate-900 text-white font-semibold"
              >
                Create KB
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

// ============================================================================
// 8. WORKFLOW METRICS VIEW
// ============================================================================

function WorkflowMetricsView({ onNotify }) {
  // Defaults to Health_Risk_Project + Generation (matches observed empty state)
  const [project, setProject] = useState("Health_Risk_Project");
  const [workflow, setWorkflow] = useState("All");
  const [source, setSource] = useState("Generation");
  const [timeRange, setTimeRange] = useState("7d");
  const [activeTab, setActiveTab] = useState("LLM Calls & Tokens");

  const hasData = useMemo(() => {
    return (
      source === "Runtime" ||
      project === "Manufacturing" ||
      project === "ITSM_Ops"
    );
  }, [source, project]);

  const metricsData = useMemo(() => {
    if (!hasData) {
      return {
        totalTokens: "0",
        inputTokens: "0",
        outputTokens: "0",
        requestsErrors: "0 / 0",
        counts: [0, 0, 0, 0, 0, 0, 0],
        latency: [0, 0, 0, 0, 0, 0, 0],
        inSeries: [0, 0, 0, 0, 0, 0, 0],
        outSeries: [0, 0, 0, 0, 0, 0, 0],
      };
    }
    const mult = timeRange === "30d" ? 3.2 : timeRange === "24h" ? 0.45 : 1;
    return {
      totalTokens: Math.round(48620 * mult).toLocaleString(),
      inputTokens: Math.round(33180 * mult).toLocaleString(),
      outputTokens: Math.round(15440 * mult).toLocaleString(),
      requestsErrors: `${Math.round(142 * mult)} / 1`,
      counts: [14, 22, 19, 28, 24, 31, 18].map((n) => Math.round(n * mult)),
      latency: [420, 465, 390, 510, 445, 430, 405],
      inSeries: [3200, 5400, 4600, 6800, 5200, 5980, 4100].map((n) =>
        Math.round(n * mult),
      ),
      outSeries: [1500, 2400, 2100, 3100, 2500, 2840, 1900].map((n) =>
        Math.round(n * mult),
      ),
    };
  }, [hasData, timeRange]);

  const renderChartCard = (title, subtitle, series, strokeColor) => {
    const maxVal = Math.max(...series, 1);
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-5 min-h-[260px] flex flex-col justify-between">
        <div>
          <div className="text-sm font-semibold text-slate-900">{title}</div>
          <div className="text-xs text-slate-400 mt-0.5">{subtitle}</div>
        </div>

        {hasData ? (
          <div className="mt-4">
            <svg viewBox="0 0 360 110" className="w-full h-28 overflow-visible">
              {[0, 36, 72, 108].map((y) => (
                <line
                  key={y}
                  x1="0"
                  y1={y}
                  x2="360"
                  y2={y}
                  stroke="#E2E8F0"
                  strokeDasharray="2 2"
                  strokeWidth="1"
                />
              ))}
              <polyline
                fill="none"
                stroke={strokeColor}
                strokeWidth="2.5"
                points={series
                  .map((v, i) => {
                    const x = (i / (series.length - 1)) * 360;
                    const y = 104 - (v / maxVal) * 92;
                    return `${x},${y}`;
                  })
                  .join(" ")}
              />
              {series.map((v, i) => {
                const x = (i / (series.length - 1)) * 360;
                const y = 104 - (v / maxVal) * 92;
                return (
                  <circle key={i} cx={x} cy={y} r="3.5" fill={strokeColor} />
                );
              })}
            </svg>
            <div className="flex justify-between text-[10px] text-slate-400 mt-2">
              <span>Day 1</span>
              <span>Day 2</span>
              <span>Day 3</span>
              <span>Day 4</span>
              <span>Day 5</span>
              <span>Day 6</span>
              <span>Today</span>
            </div>
          </div>
        ) : (
          <div className="flex-1 flex items-center justify-center text-xs text-slate-400 py-14">
            No charting data found
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Workflow Metrics
        </h1>
        <p className="text-sm text-slate-500 mt-0.5">
          LLM usage for workflow generation and runtime
        </p>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <label className="block text-[11px] font-medium text-slate-600 mb-1">
            Project
          </label>
          <select
            value={project}
            onChange={(e) => setProject(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-900 min-w-[170px]"
          >
            <option value="Health_Risk_Project">Health_Risk_Project</option>
            <option value="Manufacturing">Manufacturing</option>
            <option value="ITSM_Ops">ITSM_Ops</option>
            <option value="BFSI">BFSI</option>
            <option value="dipa">dipa</option>
          </select>
        </div>

        <div>
          <label className="block text-[11px] font-medium text-slate-600 mb-1">
            Workflow
          </label>
          <select
            value={workflow}
            onChange={(e) => setWorkflow(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-900 min-w-[130px]"
          >
            <option value="All">All</option>
            <option value="capa_management">capa_management</option>
            <option value="itsm_incident_enrichment1">
              itsm_incident_enrichment1
            </option>
            <option value="doc_chat">doc_chat</option>
          </select>
        </div>

        <div>
          <label className="block text-[11px] font-medium text-slate-600 mb-1">
            Source
          </label>
          <select
            value={source}
            onChange={(e) => setSource(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-900 min-w-[140px]"
          >
            <option value="Generation">Generation</option>
            <option value="Runtime">Runtime</option>
          </select>
        </div>

        <div>
          <label className="block text-[11px] font-medium text-slate-600 mb-1">
            Time range (UTC)
          </label>
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-900 min-w-[120px]"
          >
            <option value="7d">7d</option>
            <option value="24h">24h</option>
            <option value="30d">30d</option>
          </select>
        </div>

        <button
          type="button"
          onClick={() =>
            onNotify(
              `Queried telemetry for ${project} • Source: ${source} • Window: ${timeRange} (UTC).`,
            )
          }
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh
        </button>
      </div>

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
            TOTAL TOKENS
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-1.5">
            {metricsData.totalTokens}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
            INPUT
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-1.5">
            {metricsData.inputTokens}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
            OUTPUT
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-1.5">
            {metricsData.outputTokens}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
            REQUESTS / ERRORS
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-1.5">
            {metricsData.requestsErrors}
          </div>
        </div>
      </div>

      {/* Sub-Tabs */}
      <div className="inline-flex items-center gap-1 bg-slate-100 p-1 rounded-xl border border-slate-200 text-xs">
        {["LLM Calls & Tokens", "By Agent & Events", "Runtime Stats"].map(
          (tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setActiveTab(tab)}
              className={`px-3.5 py-1.5 rounded-lg font-semibold transition-colors ${
                activeTab === tab
                  ? "bg-white text-slate-900 shadow-2xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {tab}
            </button>
          ),
        )}
      </div>

      {/* Time-Series Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {renderChartCard(
          activeTab === "LLM Calls & Tokens"
            ? "LLM Count"
            : activeTab === "By Agent & Events"
              ? "Agent Invocations"
              : "Worker Queue Depth",
          "Number of LLM calls over time (UTC)",
          metricsData.counts,
          "#6366F1",
        )}
        {renderChartCard(
          "LLM Latency",
          "Average LLM call latency over time (UTC)",
          metricsData.latency,
          "#0EA5E9",
        )}
        {renderChartCard(
          "Input Tokens",
          "Total input tokens over time (UTC)",
          metricsData.inSeries,
          "#8B5CF6",
        )}
        {renderChartCard(
          "Output Tokens",
          "Total output tokens over time (UTC)",
          metricsData.outSeries,
          "#10B981",
        )}
      </div>
    </div>
  );
}

// ============================================================================
// SECONDARY MODULE FALLBACK VIEW (For Other Sidebar Routes)
// ============================================================================

function SecondaryModuleView({ routeKey, onNavigate, onNotify }) {
  const metaMap = {
    notifications: {
      title: "Notifications",
      desc: "System health alerts, pipeline completions, and governance notices.",
      count: "0 unread",
    },
    projects: {
      title: "Projects",
      desc: "Workspace isolation across ML pipelines, workflows, agents, and knowledge bases.",
      count: "16 projects",
    },
    "platform-settings": {
      title: "Platform Settings",
      desc: "Cluster runtime defaults, environment endpoints, and security policies.",
      count: "107.215.217.235",
    },
    "deployed-workflows": {
      title: "Deployed Workflows",
      desc: "Published workflow endpoints and active invocation pathways.",
      count: "27 workflows",
    },
    datasources: {
      title: "Datasources",
      desc: "Batch and streaming ingestion connectors (AWS, Kafka, SQL, Object Storage).",
      count: "3 configured",
    },
    datasinks: {
      title: "Datasinks",
      desc: "Static batch and event stream sinks feeding feature datasets.",
      count: "2 active",
    },
    featurestores: {
      title: "Featurestores",
      desc: "Versioned feature tables and point-in-time feature definitions.",
      count: "24 features",
    },
    datasets: {
      title: "Datasets",
      desc: "Assembled training and evaluation datasets from Foresight pipelines.",
      count: "health_risk_dataset",
    },
    experiments: {
      title: "Experiments",
      desc: "Model training runs, hyperparameters, and evaluation metrics.",
      count: "health_risk_exp",
    },
    models: {
      title: "Models",
      desc: "Registered ML model artifacts and stage promotion history.",
      count: "Deep Learning",
    },
    servings: {
      title: "Servings",
      desc: "Live model inference endpoints available to applications and workflows.",
      count: "1 endpoint",
    },
    "search-features": {
      title: "Search Features",
      desc: "Discover reusable features across projects and pipelines.",
      count: "Indexed",
    },
    deployments: {
      title: "Deployments",
      desc: "Manage runtime workflow deployments and invocation endpoints.",
      count: "Active",
    },
    "mcp-registry": {
      title: "MCP Registry",
      desc: "Model Context Protocol tool servers and external context providers.",
      count: "Connected",
    },
    "identity-registry": {
      title: "Identity Registry",
      desc: "Scoped credentials, vault secret bindings, and delegated identities.",
      count: "Vault / 1Password",
    },
    "function-registry": {
      title: "Function Registry",
      desc: "Deterministic helper functions for validation, math, and transformations.",
      count: "Ready",
    },
    members: {
      title: "Members",
      desc: "Platform users, workspace roles, and access permissions.",
      count: "Aizen Demo User",
    },
  };

  const info = metaMap[routeKey] || {
    title: "Platform Module",
    desc: "JKAIVerse AI Platform module workspace.",
    count: "Active",
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            {info.title}
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">{info.desc}</p>
        </div>
        <span className="px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700 text-xs font-semibold">
          {info.count}
        </span>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-4">
        <div className="text-xs text-slate-600 leading-relaxed">
          This module is connected to the active JKAIVerse workspace session (
          <code className="text-slate-900">107.215.217.235/aizen/gui/</code>).
          Jump directly to a supported interactive workspace:
        </div>
        <div className="quick-routes quick-routes--compact">
          <RouteShortcut route="studio" onNavigate={onNavigate} />
          <RouteShortcut route="workflows" onNavigate={onNavigate} />
          <RouteShortcut route="agents" onNavigate={onNavigate} />
          <button
            type="button"
            className="ui-button ui-button--secondary"
            onClick={() => onNotify(`Verified health for ${info.title}.`)}
          >
            Run Module Check
          </button>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// MAIN APP SHELL (Collapsible Sidebar + Route Switch + Profile Footer)
// ============================================================================

function AuthenticationScreen({ onLogin, onRegister, onMfaLogin }) {
  const [isRegister, setIsRegister] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tenantId, setTenantId] = useState("");
  const [tenants, setTenants] = useState([]);
  const [challenge, setChallenge] = useState(() =>
    new URLSearchParams(window.location.search).get("mfa_challenge"),
  );
  const [verificationCode, setVerificationCode] = useState("");
  const [mfaSource, setMfaSource] = useState(() =>
    new URLSearchParams(window.location.search).has("mfa_challenge")
      ? "entra"
      : "password",
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (challenge) {
        await onMfaLogin(challenge, verificationCode, mfaSource);
      } else {
        const result = isRegister
          ? await onRegister({ name, email, password }, tenantId)
          : await onLogin({ email, password }, tenantId);
        if (result?.tenant_required) {
          setTenants(result.tenants);
          setTenantId(result.tenants[0]?.id || "");
        } else if (result?.mfa_required) {
          setChallenge(result.challenge);
          setMfaSource("password");
        }
      }
    } catch (requestError) {
      setError(requestError.message || "Authentication failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <form
        onSubmit={submit}
        className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-7 shadow-sm space-y-5"
      >
        <div>
          <h1 className="text-xl font-bold text-slate-900">JKAIVerse</h1>
          <p className="mt-1 text-sm text-slate-500">
            {challenge
              ? "Enter the verification code sent to your email."
              : isRegister
                ? "Create an account to connect to your workspace."
                : "Sign in to load your workspace data."}
          </p>
        </div>
        {!challenge && isRegister && (
          <FormField
            id="auth-name"
            label="Name"
            required
            minLength={1}
            maxLength={100}
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        )}
        {!challenge && (
          <>
            <FormField
              id="auth-email"
              label="Email"
              required
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
            <FormField
              id="auth-password"
              label="Password"
              required
              type="password"
              autoComplete={isRegister ? "new-password" : "current-password"}
              minLength={isRegister ? 8 : 1}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            {tenants.length > 0 && (
              <FormField
                as="select"
                id="auth-workspace"
                label="Workspace"
                required
                value={tenantId}
                onChange={(event) => setTenantId(event.target.value)}
              >
                {tenants.map((tenant) => (
                  <option key={tenant.id} value={tenant.id}>
                    {tenant.name}
                  </option>
                ))}
              </FormField>
            )}
          </>
        )}
        {challenge && (
          <FormField
            id="auth-verification-code"
            label="Verification code"
            required
            inputMode="numeric"
            pattern="[0-9]{6}"
            maxLength={6}
            value={verificationCode}
            onChange={(event) => setVerificationCode(event.target.value)}
          />
        )}
        {error && (
          <div
            role="alert"
            className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700"
          >
            {error}
          </div>
        )}
        <button
          disabled={busy}
          className="w-full rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
        >
          {busy
            ? "Please wait…"
            : challenge
              ? "Verify and continue"
              : isRegister
                ? "Create account"
                : tenants.length
                  ? "Continue to workspace"
                  : "Sign in"}
        </button>
        {!challenge && (
          <>
            <a
              href={authApi.entraLoginUrl}
              className="block w-full text-center text-sm font-medium text-indigo-700"
            >
              Sign in with Microsoft Entra
            </a>
            <button
              type="button"
              onClick={() => {
                setIsRegister((value) => !value);
                setTenants([]);
                setTenantId("");
                setError("");
              }}
              className="w-full text-sm font-medium text-indigo-700"
            >
              {isRegister
                ? "Already registered? Sign in"
                : "Need an account? Register"}
            </button>
          </>
        )}
      </form>
    </div>
  );
}

function ServerState({
  title,
  message,
  busy = false,
  onRetry,
  onAction,
  actionLabel,
  onSignOut,
}) {
  return (
    <div className="min-h-[320px] rounded-xl border border-slate-200 bg-white flex flex-col items-center justify-center p-8 text-center">
      {busy && (
        <RefreshCw className="mb-4 h-6 w-6 animate-spin text-slate-500" />
      )}
      <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
      {message && (
        <p role="alert" className="mt-2 max-w-lg text-sm text-slate-500">
          {message}
        </p>
      )}
      <div className="mt-5 flex flex-wrap justify-center gap-2">
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white"
          >
            Retry
          </button>
        )}
        {onAction && (
          <button
            type="button"
            onClick={onAction}
            className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white"
          >
            {actionLabel}
          </button>
        )}
        {onSignOut && (
          <button
            type="button"
            onClick={onSignOut}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700"
          >
            Sign in again
          </button>
        )}
      </div>
    </div>
  );
}

function DomainResourcesView({ routeKey, items = [], onCreate, onRefresh }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const title =
    {
      llms: "LLM Configurations",
      "knowledge-bases": "Knowledge Bases",
      "openapi-registry": "OpenAPI Registry",
      "mcp-registry": "MCP Registry",
      "identity-registry": "Identity Registry",
      "function-registry": "Function Registry",
      featurestores: "Feature Stores",
      auditLogs: "Audit Logs",
    }[routeKey] ||
    routeKey
      .replace(/-/g, " ")
      .replace(/\b\w/g, (letter) => letter.toUpperCase());

  const submit = (event) => {
    event.preventDefault();
    if (!name.trim()) return;
    onCreate({ name: name.trim(), description: description.trim() });
    setName("");
    setDescription("");
  };

  return (
    <section className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
        <p className="mt-1 text-sm text-slate-500">
          Records are loaded from the JKAIVerse API.
        </p>
        {onRefresh && (
          <button
            type="button"
            onClick={onRefresh}
            className="mt-3 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700"
          >
            Refresh
          </button>
        )}
      </div>
      <form
        onSubmit={submit}
        className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-2"
      >
        <FormField
          id="resource-name"
          label={`${title} name`}
          required
          value={name}
          onChange={(event) => setName(event.target.value)}
          placeholder="Name"
        />
        <FormField
          id="resource-description"
          label="Description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          placeholder="Description (optional)"
        />
        <div className="sm:col-span-2">
          <button type="submit" className="ui-button ui-button--primary">
            Create
          </button>
        </div>
      </form>
      {items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
          No {title.toLowerCase()} yet. Create one to get started.
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          {items.map((item) => (
            <div
              key={item.id}
              className="border-b border-slate-100 px-4 py-3 last:border-b-0"
            >
              <div className="text-sm font-semibold text-slate-900">
                {item.name}
              </div>
              {item.description && (
                <div className="mt-1 text-xs text-slate-500">
                  {item.description}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export function App() {
  const [activeRoute, setActiveRoute] = useState("homepage");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const mobileNavToggleRef = useRef(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [authReady, setAuthReady] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);
  const [tenantOptions, setTenantOptions] = useState([]);
  const [selectedTenantId, setSelectedTenantId] = useState("");
  const [selectedProjectFilter, setSelectedProjectFilter] = useState("");
  const [toast, setToast] = useState(null);
  const [showLogoutConfirmation, setShowLogoutConfirmation] = useState(false);
  const [showNewProjectModal, setShowNewProjectModal] = useState(false);
  const [createWorkflowRequest, setCreateWorkflowRequest] = useState(0);
  const [newProjName, setNewProjName] = useState("");
  const [newProjDesc, setNewProjDesc] = useState("");
  const [favorites, setFavorites] = useStoredList("jkaiverse-favorites");
  const [recent, setRecent] = useStoredList("jkaiverse-recent");
  useEffect(() => {
    if (!mobileNavOpen) return undefined;
    document.querySelector("#primary-navigation nav button")?.focus();
    const closeOnEscape = (event) => {
      if (event.key === "Escape") {
        setMobileNavOpen(false);
        mobileNavToggleRef.current?.focus();
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [mobileNavOpen]);
  useEffect(() => {
    if (!showNewProjectModal) return undefined;
    const dialog = document.getElementById("new-project-dialog");
    const focusable = dialog?.querySelectorAll(
      "button:not([disabled]), input:not([disabled]), textarea:not([disabled])",
    );
    focusable?.[0]?.focus();
    const handleDialogKeys = (event) => {
      if (event.key === "Escape") {
        setShowNewProjectModal(false);
      } else if (event.key === "Tab" && focusable?.length) {
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", handleDialogKeys);
    return () => window.removeEventListener("keydown", handleDialogKeys);
  }, [showNewProjectModal]);
  const queryClient = useQueryClient();
  const projectRoutes = new Set(["homepage", "projects"]);
  const domainRoutes = {
    agents: "agents",
    llms: "llmConfigurations",
    workflows: "workflows",
    "deployed-workflows": "deployments",
    "knowledge-bases": "knowledgeBases",
    datasources: "datasources",
    datasinks: "datasinks",
    datasets: "datasets",
    featurestores: "featureStores",
    experiments: "experiments",
    models: "models",
    deployments: "deployments",
    servings: "servings",
    "openapi-registry": "openapiRegistry",
    "mcp-registry": "mcpRegistry",
    "identity-registry": "identityRegistry",
    "function-registry": "functionRegistry",
    notifications: "notifications",
    metrics: "metrics",
  };
  const activeDomain = domainRoutes[activeRoute];
  const projectsQuery = useProjects(isAuthenticated);
  const domainQuery = useDomain(
    activeDomain || "agents",
    isAuthenticated && Boolean(activeDomain),
  );
  const createProject = useCreateProject();
  const createDomainItem = useCreateDomainItem(activeDomain || "agents");
  const projects = projectsQuery.data || [];
  const domainItems = domainQuery.data || [];

  useEffect(() => {
    let active = true;
    authApi
      .me()
      .then((user) => {
        if (active) {
          setCurrentUser(user);
          setIsAuthenticated(true);
          setSelectedTenantId(user.active_tenant_id || "");
          authApi
            .tenants()
            .then(setTenantOptions)
            .catch(() => setTenantOptions([]));
        }
      })
      .catch(() => {
        if (active) {
          setCurrentUser(null);
          setIsAuthenticated(false);
        }
      })
      .finally(() => {
        if (active) setAuthReady(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const notify = useCallback((message, type = "success") => {
    setToast({ message, type });
  }, []);

  const navigateTo = useCallback(
    (route, resource) => {
      setActiveRoute(route);
      if (mobileNavOpen) {
        requestAnimationFrame(() =>
          document.getElementById("main-content")?.focus(),
        );
      }
      setMobileNavOpen(false);
      const navItem = NAV_SECTIONS.flatMap((section) => section.items).find(
        (item) => item.id === route,
      );
      const recentResource =
        resource ||
        (navItem && {
          id: `route:${navItem.id}`,
          kind: "route",
          label: navItem.label,
          route: navItem.id,
        });
      if (recentResource) {
        setRecent((items) =>
          [
            recentResource,
            ...items.filter((item) => item.id !== recentResource.id),
          ].slice(0, 5),
        );
      }
    },
    [mobileNavOpen, setRecent],
  );

  const navigateToResource = useCallback(
    (resource) => {
      if (resource.kind === "project") {
        setSelectedProjectFilter(resource.projectName);
      }
      navigateTo(resource.route, resource);
    },
    [navigateTo],
  );

  const selectProjectFromSearch = useCallback(
    (project) => {
      navigateToResource({
        id: `project:${project.id}`,
        kind: "project",
        label: project.name,
        projectId: project.id,
        projectName: project.name,
        route: "projects",
      });
    },
    [navigateToResource],
  );

  const toggleFavorite = useCallback(
    (resource) => {
      const existing = favorites.some((item) => item.id === resource.id);
      const previous = favorites;
      const next = existing
        ? favorites.filter((item) => item.id !== resource.id)
        : [resource, ...favorites];
      setFavorites(next);
      setToast({
        message: existing
          ? `Removed ${resource.label} from favorites.`
          : `Added ${resource.label} to favorites.`,
        undo: () => setFavorites(previous),
      });
    },
    [favorites, setFavorites],
  );

  const acceptSession = async (user) => {
    setCurrentUser(user);
    setIsAuthenticated(true);
    setSelectedTenantId(user.active_tenant_id || "");
    setTenantOptions(await authApi.tenants());
    await queryClient.invalidateQueries();
  };

  const handleLogin = async (credentials, tenantId) => {
    const result = await authApi.login(credentials, tenantId);
    if (result.user) await acceptSession(result.user);
    return result;
  };

  const handleMfaLogin = async (challenge, code, source) => {
    const result =
      source === "entra"
        ? await authApi.entraMfa(challenge, code)
        : await authApi.loginMfa(challenge, code);
    if (source === "entra") {
      window.history.replaceState({}, "", window.location.pathname);
    }
    await acceptSession(result.user);
  };

  const handleRegister = async (profile, tenantId) => {
    await authApi.register(profile);
    return handleLogin(
      { email: profile.email, password: profile.password },
      tenantId,
    );
  };

  const handleLogout = async () => {
    try {
      await authApi.logout();
    } finally {
      setCurrentUser(null);
      setIsAuthenticated(false);
      setTenantOptions([]);
      setSelectedTenantId("");
      queryClient.clear();
    }
  };

  const handleTenantSwitch = async (tenantId) => {
    try {
      const result = await authApi.switchTenant(tenantId);
      setCurrentUser(result.user);
      setSelectedTenantId(tenantId);
      await queryClient.invalidateQueries();
    } catch (error) {
      notify(error.message || "Unable to switch workspace.", "error");
    }
  };

  const saveDomainRecord = async (item, successMessage) => {
    try {
      await createDomainItem.mutateAsync(item);
      notify(successMessage);
    } catch (error) {
      notify(error.message || "Unable to save this item.", "error");
    }
  };

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(t);
  }, [toast]);

  const handleCreateProject = async (e) => {
    e.preventDefault();
    if (!newProjName.trim()) return;
    try {
      await createProject.mutateAsync({
        name: newProjName.trim(),
        description: newProjDesc.trim(),
        tags: [],
        accent: "blue",
      });
      notify(`Created project "${newProjName.trim()}".`);
      setNewProjName("");
      setNewProjDesc("");
      setShowNewProjectModal(false);
    } catch (error) {
      notify(error.message || "Unable to create project.", "error");
    }
  };

  const handleCreateSampleProject = async () => {
    const sampleProject = {
      name: "JKAIVerse Demo Project",
      description:
        "A starter project for exploring workflows, agents, and platform features.",
      tags: ["demo"],
      accent: "blue",
    };
    try {
      await createProject.mutateAsync(sampleProject);
      notify(`Created sample project "${sampleProject.name}".`);
    } catch (error) {
      notify(error.message || "Unable to create sample project.", "error");
    }
  };

  const totalProjectsCount = projects.length;
  const activeNavItem = NAV_SECTIONS.flatMap((section) => section.items).find(
    (item) => item.id === activeRoute,
  );
  const activeRouteResource = {
    id: `route:${activeRoute}`,
    kind: "route",
    label: activeNavItem?.label || activeRoute,
    route: activeRoute,
  };

  const renderMainContent = () => {
    const query = projectRoutes.has(activeRoute)
      ? projectsQuery
      : activeDomain
        ? domainQuery
        : null;
    if (query?.isPending) {
      return <ServerState title="Loading workspace data..." busy />;
    }
    if (query?.isError) {
      return (
        <ServerState
          title="Could not load workspace data"
          message={query.error?.message}
          onRetry={() => query.refetch()}
          onSignOut={
            query.error?.status === 401
              ? () => setShowLogoutConfirmation(true)
              : undefined
          }
        />
      );
    }
    if (
      activeDomain &&
      domainItems.length === 0 &&
      activeRoute !== "workflows"
    ) {
      return (
        <DomainResourcesView
          routeKey={activeRoute}
          onCreate={(item) => saveDomainRecord(item, `Created "${item.name}".`)}
          onRefresh={() => domainQuery.refetch()}
        />
      );
    }
    if (activeRoute === "projects" && projects.length === 0) {
      return (
        <ProjectEmptyState
          onOpenNewProject={() => setShowNewProjectModal(true)}
          onCreateSampleProject={handleCreateSampleProject}
          isCreatingSampleProject={createProject.isPending}
        />
      );
    }
    switch (activeRoute) {
      case "homepage":
        return (
          <HomepageView
            projects={projects}
            onNavigate={navigateTo}
            onOpenNewProject={() => setShowNewProjectModal(true)}
            onCreateSampleProject={handleCreateSampleProject}
            isCreatingSampleProject={createProject.isPending}
            onOpenNewWorkflow={() => {
              navigateTo("workflows");
              setCreateWorkflowRequest((request) => request + 1);
            }}
            selectedProjectFilter={selectedProjectFilter}
            onSelectProject={setSelectedProjectFilter}
            favorites={favorites}
            onToggleFavorite={toggleFavorite}
          />
        );
      case "projects":
        return (
          <ProjectsView
            projects={projects}
            selectedProjectFilter={selectedProjectFilter}
            onSelectProject={setSelectedProjectFilter}
            onNavigate={navigateTo}
            onOpenNewProject={() => setShowNewProjectModal(true)}
            favorites={favorites}
            onToggleFavorite={toggleFavorite}
          />
        );
      case "studio":
        return <ForesightStudioView onNotify={notify} />;
      case "workflows":
        return (
          <WorkflowsView
            workflows={domainItems}
            projectsCount={totalProjectsCount}
            selectedProjectFilter={selectedProjectFilter}
            createWorkflowRequest={createWorkflowRequest}
            onWorkflowCreateRequestHandled={() => setCreateWorkflowRequest(0)}
            onAddWorkflow={(wf) =>
              saveDomainRecord(wf, `Created workflow "${wf.name}".`)
            }
            onRefresh={() => domainQuery.refetch()}
            onNotify={notify}
          />
        );
      case "agents":
        return (
          <AgentsView
            agents={domainItems}
            projectsCount={totalProjectsCount}
            onAddAgent={(ag) =>
              saveDomainRecord(ag, `Created agent "${ag.name}".`)
            }
            onRefresh={() => domainQuery.refetch()}
            onNotify={notify}
          />
        );
      case "llms":
        return (
          <LlmConfigurationsView
            llms={domainItems}
            onAddLlm={(item) =>
              saveDomainRecord(
                item,
                `Registered LLM configuration "${item.name}".`,
              )
            }
            onRefresh={() => domainQuery.refetch()}
            onNotify={notify}
          />
        );
      case "openapi-registry":
        return (
          <OpenApiRegistryView
            specs={domainItems}
            onRegisterSpec={(sp) =>
              saveDomainRecord(
                { ...sp, name: sp.provider },
                `Registered OpenAPI provider "${sp.provider}".`,
              )
            }
            onRefresh={() => domainQuery.refetch()}
            onNotify={notify}
          />
        );
      case "knowledge-bases":
        return (
          <KnowledgeBasesView
            kbs={domainItems}
            projectsCount={totalProjectsCount}
            onAddKb={(kb) =>
              saveDomainRecord(kb, `Created Knowledge Base "${kb.name}".`)
            }
            onRefresh={() => domainQuery.refetch()}
            onNotify={notify}
          />
        );
      default:
        if (activeDomain) {
          return (
            <DomainResourcesView
              routeKey={activeRoute}
              items={domainItems}
              onCreate={(item) =>
                saveDomainRecord(item, `Created "${item.name}".`)
              }
              onRefresh={() => domainQuery.refetch()}
            />
          );
        }
        return (
          <SecondaryModuleView
            routeKey={activeRoute}
            onNavigate={navigateTo}
            onNotify={notify}
          />
        );
    }
  };

  if (!authReady) {
    return (
      <ServerState
        title="Restoring session"
        message="Checking your secure session…"
        busy
      />
    );
  }

  if (!isAuthenticated) {
    return (
      <AuthenticationScreen
        onLogin={handleLogin}
        onRegister={handleRegister}
        onMfaLogin={handleMfaLogin}
      />
    );
  }

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      {mobileNavOpen && (
        <button
          type="button"
          aria-label="Close navigation"
          className="mobile-nav-backdrop"
          onClick={() => setMobileNavOpen(false)}
        />
      )}
      <aside
        id="primary-navigation"
        className={`app-sidebar ${sidebarCollapsed ? "app-sidebar--collapsed" : ""} ${
          mobileNavOpen ? "app-sidebar--open" : ""
        }`}
      >
        <div className="app-sidebar__content">
          {/* Brand + Collapse Button */}
          <div className="flex items-center justify-between px-1 pt-0.5">
            <JKAIVerseBrandLogo collapsed={sidebarCollapsed} />
            <button
              type="button"
              onClick={() => setSidebarCollapsed((c) => !c)}
              className="app-sidebar__collapse p-1.5 rounded-lg"
              aria-label={
                sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"
              }
              title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {sidebarCollapsed ? (
                <ChevronRight className="w-4 h-4" />
              ) : (
                <ChevronLeft className="w-4 h-4" />
              )}
            </button>
          </div>

          <nav aria-label="Primary navigation" className="space-y-5">
            {NAV_SECTIONS.map((section) => (
              <div key={section.label} className="space-y-1">
                {!sidebarCollapsed && (
                  <div className="app-sidebar__section-label px-2.5">
                    {section.label}
                  </div>
                )}
                <div className="space-y-0.5">
                  {section.items.map((item) => {
                    const Icon = item.icon;
                    const active = activeRoute === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => navigateTo(item.id)}
                        aria-current={active ? "page" : undefined}
                        title={sidebarCollapsed ? item.label : undefined}
                        className={`app-sidebar__nav-item w-full flex items-center gap-2.5 px-2.5 py-2 text-sm ${
                          active ? "font-semibold" : "font-medium"
                        }`}
                      >
                        <Icon
                          aria-hidden="true"
                          className="app-sidebar__nav-icon w-4 h-4 shrink-0"
                        />
                        {!sidebarCollapsed && (
                          <span className="truncate">{item.label}</span>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </nav>
        </div>

        {/* Bottom-Left Aizen Demo User Profile Footer */}
        <div className="app-sidebar__footer p-3 border-t flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <div className="app-sidebar__avatar w-8 h-8 rounded-full font-bold text-sm flex items-center justify-center shrink-0">
              AD
            </div>
            {!sidebarCollapsed && (
              <div className="truncate">
                <div className="app-sidebar__user-name text-sm font-medium truncate">
                  {currentUser?.name || "Workspace User"}
                </div>
                <div className="app-sidebar__user-meta font-mono truncate">
                  {currentUser?.email || "Authenticated session"}
                </div>
                {tenantOptions.length > 1 && (
                  <select
                    aria-label="Active workspace"
                    value={selectedTenantId}
                    onChange={(event) => handleTenantSwitch(event.target.value)}
                    className="app-sidebar__user-meta mt-1 max-w-[150px] bg-transparent"
                  >
                    {tenantOptions.map((tenant) => (
                      <option key={tenant.id} value={tenant.id}>
                        {tenant.name}
                      </option>
                    ))}
                  </select>
                )}
              </div>
            )}
          </div>
          {!sidebarCollapsed && (
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => setShowLogoutConfirmation(true)}
                className="app-sidebar__utility-button rounded px-2 py-1 text-xs font-semibold"
                title="Sign out"
              >
                Sign out
              </button>
              <button
                type="button"
                onClick={() => notify("Light mode active.")}
                className="app-sidebar__utility-button p-1 rounded"
                title="Theme"
              >
                <Sun className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() => navigateTo("platform-settings")}
                className="app-sidebar__utility-button p-1 rounded"
                title="Platform Settings"
              >
                <Settings className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
        </div>
      </aside>

      <main id="main-content" className="app-main" tabIndex="-1">
        <div className="app-main__inner">
          <header className="app-topbar">
            <button
              ref={mobileNavToggleRef}
              type="button"
              className="mobile-nav-toggle"
              aria-label="Open navigation"
              aria-expanded={mobileNavOpen}
              aria-controls="primary-navigation"
              onClick={() => setMobileNavOpen(true)}
            >
              <Menu aria-hidden="true" />
            </button>
            <Breadcrumbs activeRoute={activeRoute} onNavigate={navigateTo} />
            <FavoriteToggle
              resource={activeRouteResource}
              favorites={favorites}
              onToggle={toggleFavorite}
            />
            <GlobalSearch
              projects={projects}
              onNavigate={navigateTo}
              onSelectProject={selectProjectFromSearch}
            />
          </header>
          <ResourceQuickAccess
            favorites={favorites}
            recent={recent}
            onNavigate={navigateToResource}
            onToggleFavorite={toggleFavorite}
          />
          <div className="app-page-content">{renderMainContent()}</div>
        </div>
      </main>

      {/* New Project Modal */}
      {showNewProjectModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleCreateProject}
            id="new-project-dialog"
            className="bg-white border border-slate-200 rounded-2xl shadow-xl w-full max-w-md p-6 space-y-4 text-xs"
            role="dialog"
            aria-modal="true"
            aria-labelledby="new-project-title"
          >
            <div className="flex items-center justify-between">
              <h3
                id="new-project-title"
                className="text-base font-bold text-slate-900"
              >
                New Project
              </h3>
              <button
                type="button"
                onClick={() => setShowNewProjectModal(false)}
                className="p-1 rounded-lg text-slate-400 hover:text-slate-700"
                aria-label="Close new project form"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <FormField
              id="new-project-name"
              label="Project name"
              required
              autoFocus
              value={newProjName}
              onChange={(e) => setNewProjName(e.target.value)}
              placeholder="e.g., Mill_Predictive_Maintenance"
            />
            <FormField
              as="textarea"
              id="new-project-description"
              label="Description"
              rows={3}
              value={newProjDesc}
              onChange={(e) => setNewProjDesc(e.target.value)}
              placeholder="Project scope, ML pipelines, and workflows..."
            />
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowNewProjectModal(false)}
                className="ui-button ui-button--secondary"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={createProject.isPending}
                className="ui-button ui-button--primary"
              >
                {createProject.isPending ? "Creating…" : "Create Project"}
              </button>
            </div>
          </form>
        </div>
      )}

      {showLogoutConfirmation && (
        <ConfirmDialog
          title="Sign out?"
          message="You will need to sign in again to access this workspace."
          confirmLabel="Sign out"
          onCancel={() => setShowLogoutConfirmation(false)}
          onConfirm={() => {
            setShowLogoutConfirmation(false);
            handleLogout();
          }}
        />
      )}

      <ToastBanner toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}

export default App;
