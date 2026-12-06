
const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1";

let authToken = sessionStorage.getItem("webintentos_access_token");

export function setAuthToken(token) {
  authToken = token;
  if (token) sessionStorage.setItem("webintentos_access_token", token);
  else sessionStorage.removeItem("webintentos_access_token");
}

async function request(endpoint, options = {}) {
  const { headers = {}, ...rest } = options;
  const requestHeaders = { "Content-Type": "application/json", ...headers };
  if (authToken) requestHeaders.Authorization = `Bearer ${authToken}`;

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...rest,
    headers: requestHeaders,
  });

  const data = await response.json();

  if (!response.ok) {
    const detail = data.detail;
    const error = new Error(
      typeof detail === "string"
        ? detail
        : JSON.stringify(detail || "Something went wrong")
    );
    error.status = response.status;
    throw error;
  }

  return data;
}

export const api = {
  login: (email, password) =>
    request("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),

  register: (email, password) =>
    request("/auth/register", { method: "POST", body: JSON.stringify({ email, password }) }),

  getMe: () => request("/auth/me"),

  getIntegrationStatus: () => request("/integrations/status"),

  submitIntent: (objective) =>
    request("/intents/", {
      method: "POST",
      body: JSON.stringify({ objective }),
    }),

  approveWorkflow: (id) =>
    request(`/workflows/${id}/approve`, { method: "POST" }),

  executeWorkflow: (id, idempotencyKey) =>
    request(`/executions/${id}/run`, {
      method: "POST",
      headers: {
        "Idempotency-Key": idempotencyKey,
      },
    }),

  getExecution: (id) =>
    request(`/executions/${id}`),

  getExecutionSteps: (id) =>
    request(`/executions/${id}/steps`),

  getAudit: (id) =>
    request(`/executions/${id}/audit`),
};
