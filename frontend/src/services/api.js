
const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1";

async function request(endpoint, options = {}) {
  const { headers = {}, ...rest } = options;

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...rest,
    headers: {
      "Content-Type": "application/json",
      ...headers,
    },
  });

  const data = await response.json();

  if (!response.ok) {
    const detail = data.detail;
    throw new Error(
      typeof detail === "string"
        ? detail
        : JSON.stringify(detail || "Something went wrong")
    );
  }

  return data;
}

export const api = {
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

  getAudit: (id) =>
    request(`/executions/${id}/audit`),
};
