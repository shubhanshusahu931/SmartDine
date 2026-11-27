/**
 * SmartDine Role-Based Authentication & Guard
 */

const Auth = {
  getToken() {
    return localStorage.getItem("smartdine_token");
  },

  getUser() {
    const raw = localStorage.getItem("smartdine_user");
    return raw ? JSON.parse(raw) : null;
  },

  isAuthenticated() {
    return !!this.getToken();
  },

  setSession(token, user) {
    localStorage.setItem("smartdine_token", token);
    localStorage.setItem("smartdine_user", JSON.stringify(user));
  },

  logout() {
    localStorage.removeItem("smartdine_token");
    localStorage.removeItem("smartdine_user");
    window.location.href = "/auth/login.html";
  },

  async login(email, password) {
    const data = await API.post("/api/auth/login", { email, password });
    this.setSession(data.access_token, {
      id: data.user_id,
      email: email,
      full_name: data.full_name,
      role: data.role,
      restaurant_id: data.restaurant_id
    });
    return data;
  },

  redirectByRole(role) {
    switch (role) {
      case "super_admin":
      case "restaurant_admin":
        window.location.href = "/admin/index.html";
        break;
      case "kitchen_staff":
        window.location.href = "/kitchen/index.html";
        break;
      case "waiter":
        window.location.href = "/waiter/index.html";
        break;
      default:
        window.location.href = "/auth/login.html";
    }
  },

  requireAuth(allowedRoles = []) {
    if (!this.isAuthenticated()) {
      window.location.href = "/auth/login.html";
      return false;
    }

    const user = this.getUser();
    if (!user) {
      this.logout();
      return false;
    }

    if (allowedRoles.length > 0 && !allowedRoles.includes(user.role) && user.role !== "super_admin") {
      alert("Access Denied: You do not have permissions to access this portal.");
      this.redirectByRole(user.role);
      return false;
    }

    // Populate user UI widgets if present
    const nameEl = document.getElementById("nav-user-name");
    const roleEl = document.getElementById("nav-user-role");
    if (nameEl) nameEl.textContent = user.full_name;
    if (roleEl) roleEl.textContent = user.role.replace("_", " ");

    return true;
  }
};
