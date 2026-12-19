const API_BASE = "";

export function getToken() {
  return localStorage.getItem("cc_jwt_token") || "";
}

export function setToken(token) {
  if (token) localStorage.setItem("cc_jwt_token", token);
  else localStorage.removeItem("cc_jwt_token");
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const isFormData = options.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    let message = data.message || `Request failed (${response.status})`;
    if (typeof data.detail === "string") {
      message = data.detail;
    } else if (Array.isArray(data.detail) && data.detail.length > 0) {
      message = data.detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
    }
    throw new Error(message);
  }
  return data;
}
