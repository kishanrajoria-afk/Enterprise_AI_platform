const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

/**
 * @typedef {object} ApiRequestOptions
 * @property {string} [method]
 * @property {unknown} [body]
 * @property {string | null} [token]
 * @property {Record<string, string>} [headers]
 * @property {boolean} [retryUnauthorized]
 */

/** @typedef {{ email: string, password: string }} Credentials */
/** @typedef {{ name: string, email: string, password: string }} RegistrationProfile */
/** @typedef {{ name: string, description?: string, project_id?: string }} DomainCreatePayload */
/** @typedef {{ id: string, name: string, description?: string, project_id?: string, data?: object }} DomainResource */

export class ApiError extends Error {
  /**
   * @param {string} message
   * @param {number} status
   * @param {unknown} details
   */
  constructor(message, status, details) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

/** @returns {string | null} */
function csrfToken() {
  const cookie = document.cookie
    .split("; ")
    .find((entry) => entry.startsWith("csrf_token="));
  return cookie ? decodeURIComponent(cookie.slice("csrf_token=".length)) : null;
}

/**
 * @param {string} path
 * @param {ApiRequestOptions} [options]
 * @returns {Promise<any>}
 */
export async function apiRequest(path, options = {}) {
  const {
    method = "GET",
    body,
    token,
    headers = {},
    retryUnauthorized = true,
  } = options;
  const csrf = !["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase())
    ? csrfToken()
    : null;
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers: {
      Accept: "application/json",
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
      ...headers,
    },
    credentials: "include",
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (!response.ok) {
    if (
      response.status === 401 &&
      retryUnauthorized &&
      path !== "/auth/refresh" &&
      ![
        "/auth/login",
        "/auth/login/mfa",
        "/auth/entra/mfa",
        "/auth/register",
      ].includes(path)
    ) {
      await apiRequest("/auth/refresh", {
        method: "POST",
        retryUnauthorized: false,
      });
      return apiRequest(path, { ...options, retryUnauthorized: false });
    }
    const payload = await response.json().catch(() => null);
    const message = payload?.detail || `Request failed (${response.status})`;
    throw new ApiError(message, response.status, payload);
  }
  if (response.status === 204) return null;
  return response.json();
}

export const authApi = {
  /** @param {Credentials} credentials @param {string} [tenantId] */
  login: (credentials, tenantId) =>
    apiRequest("/auth/login", {
      method: "POST",
      body: credentials,
      headers: {
        "X-Session-Mode": "cookie",
        ...(tenantId ? { "X-Tenant-ID": tenantId } : {}),
      },
    }),
  /** @param {string} challenge @param {string} code */
  loginMfa: (challenge, code) =>
    apiRequest("/auth/login/mfa", {
      method: "POST",
      body: { challenge, code },
      headers: { "X-Session-Mode": "cookie" },
    }),
  /** @param {string} challenge @param {string} code */
  entraMfa: (challenge, code) =>
    apiRequest("/auth/entra/mfa", {
      method: "POST",
      body: { challenge, code },
    }),
  /** @param {RegistrationProfile} profile */
  register: (profile) =>
    apiRequest("/auth/register", {
      method: "POST",
      body: profile,
      token: null,
    }),
  me: () => apiRequest("/auth/me"),
  tenants: () => apiRequest("/tenants"),
  logout: () => apiRequest("/auth/logout", { method: "POST" }),
  /** @param {string} tenantId */
  switchTenant: (tenantId) =>
    apiRequest(
      `/auth/switch-tenant?tenant_id=${encodeURIComponent(tenantId)}`,
      { method: "POST" },
    ),
  entraLoginUrl: `${API_BASE_URL}/auth/entra/login`,
};

/** @type {Record<string, string>} */
const domainPaths = {
  agents: "/agents",
  llmConfigurations: "/llm-configurations",
  workflows: "/workflows",
  knowledgeBases: "/knowledge-bases",
  datasources: "/datasources",
  datasinks: "/datasinks",
  datasets: "/datasets",
  featureStores: "/feature-stores",
  experiments: "/experiments",
  models: "/models",
  deployments: "/deployments",
  servings: "/servings",
  openapiRegistry: "/openapi-registry",
  mcpRegistry: "/mcp-registry",
  identityRegistry: "/identity-registry",
  functionRegistry: "/function-registry",
  notifications: "/notifications",
  auditLogs: "/audit-logs",
  metrics: "/metrics",
};

export const projectApi = {
  list: () => apiRequest("/projects"),
  /**
   * @param {{ name: string, description?: string, tags?: string[], accent?: string, owner?: string }} project
   */
  create: (project) =>
    apiRequest("/projects", { method: "POST", body: project }),
};

export const domainApi = {
  /** @param {string} domain */
  list: (domain) => apiRequest(domainPaths[domain]),
  /** @param {string} domain @param {DomainCreatePayload} item */
  create: (domain, item) => {
    const { name, description = "", project_id, ...data } = item;
    return apiRequest(domainPaths[domain], {
      method: "POST",
      body: { name, description, project_id, data },
    });
  },
};

/** @param {DomainResource} resource */
export function normalizeDomainResource(resource) {
  return {
    ...resource.data,
    ...resource,
    ...(resource.project_id ? { project_id: resource.project_id } : {}),
  };
}
