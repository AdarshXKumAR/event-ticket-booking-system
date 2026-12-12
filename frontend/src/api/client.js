const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

function extractErrorMessage(data, fallback) {
  if (!data) return fallback;
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail.map((err) => err.msg || JSON.stringify(err)).join(", ");
  }
  return fallback;
}

export async function apiRequest(path, { method = "GET", body, token } = {}) {
  const headers = {};
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const activeToken = token ?? localStorage.getItem("auth_token");
  if (activeToken) {
    headers["Authorization"] = `Bearer ${activeToken}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    const message = extractErrorMessage(data, `Request failed (${response.status})`);
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export const authApi = {
  register: (payload) => apiRequest("/api/auth/register", { method: "POST", body: payload }),
  login: (payload) => apiRequest("/api/auth/login", { method: "POST", body: payload }),
};

export const eventsApi = {
  listUpcoming: () => apiRequest("/api/events"),
  search: (params) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== "" && value !== null && value !== undefined) {
        qs.append(key, value);
      }
    });
    const query = qs.toString();
    return apiRequest(`/api/events/search${query ? `?${query}` : ""}`);
  },
  create: (payload) => apiRequest("/api/events", { method: "POST", body: payload }),
  update: (id, payload) => apiRequest(`/api/events/${id}`, { method: "PUT", body: payload }),
  remove: (id) => apiRequest(`/api/events/${id}`, { method: "DELETE" }),
  addSeats: (id, seats) =>
    apiRequest(`/api/events/${id}/add-seats`, { method: "POST", body: { seats } }),
};

export const bookingsApi = {
  book: (eventId, tickets) =>
    apiRequest(`/api/events/${eventId}/book`, { method: "POST", body: { tickets } }),
  myBookings: () => apiRequest("/api/bookings/me"),
  cancel: (bookingId) => apiRequest(`/api/bookings/${bookingId}/cancel`, { method: "POST" }),
};
