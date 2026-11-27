/**
 * SmartDine Centralized API Client
 */

const API_BASE = window.location.origin;

const API = {
  getToken() {
    return localStorage.getItem("smartdine_token");
  },

  async request(endpoint, options = {}) {
    const url = endpoint.startsWith("http") ? endpoint : `${API_BASE}${endpoint}`;
    const headers = {
      ...options.headers,
    };

    // If payload is not FormData, default to application/json
    if (!(options.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }

    const token = this.getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    try {
      const response = await fetch(url, {
        ...options,
        headers,
      });

      if (response.status === 401) {
        // If not on login page or customer page, clear and redirect to login
        if (!window.location.pathname.includes("/auth/login") && !window.location.pathname.includes("/customer/")) {
          localStorage.removeItem("smartdine_token");
          localStorage.removeItem("smartdine_user");
          window.location.href = "/auth/login.html";
        }
      }

      if (!response.ok) {
        let errData = {};
        try {
          errData = await response.json();
        } catch (e) {
          errData = { detail: response.statusText };
        }
        throw new Error(errData.detail || "An unexpected server error occurred");
      }

      // Check if response is PDF or JSON
      const contentType = response.headers.get("content-type");
      if (contentType && contentType.includes("application/pdf")) {
        return await response.blob();
      }

      return await response.json();
    } catch (error) {
      console.error(`[API Error] ${endpoint}:`, error);
      throw error;
    }
  },

  get(endpoint, params = {}) {
    const query = new URLSearchParams(params).toString();
    const url = query ? `${endpoint}?${query}` : endpoint;
    return this.request(url, { method: "GET" });
  },

  post(endpoint, data = {}) {
    const isFormData = data instanceof FormData;
    return this.request(endpoint, {
      method: "POST",
      body: isFormData ? data : JSON.stringify(data),
    });
  },

  put(endpoint, data = {}) {
    const isFormData = data instanceof FormData;
    return this.request(endpoint, {
      method: "PUT",
      body: isFormData ? data : JSON.stringify(data),
    });
  },

  delete(endpoint) {
    return this.request(endpoint, { method: "DELETE" });
  }
};

/**
 * Toast Notification System
 */
function showToast(message, type = "info", duration = 3500) {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }

  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  
  const icon = type === "success" ? "✓" : type === "error" ? "✕" : "ℹ";
  toast.innerHTML = `
    <span style="font-weight: 800; font-size: 1.1rem;">${icon}</span>
    <span style="font-size: 0.9rem; font-weight: 500;">${message}</span>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(100%)";
    toast.style.transition = "all 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, duration);
}
