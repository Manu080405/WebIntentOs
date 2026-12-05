
const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1";

async function request(endpoint, options = {}) {
  const response = await fetch(`${API_URL}${endpoint}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Something went wrong");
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

  executeWorkflow: (id) =>
    request(`/executions/${id}/run`, { method: "POST" }),

  getExecution: (id) =>
    request(`/executions/${id}`),

  getAudit: (id) =>
    request(`/executions/${id}/audit`),
};
