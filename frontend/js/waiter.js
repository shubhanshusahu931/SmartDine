/**
 * SmartDine Waiter & Floor Plan Logic
 */

const WaiterApp = {
  restaurantId: null,
  tables: [],
  calls: [],
  ws: null,
  selectedTable: null,

  async init() {
    if (!Auth.requireAuth(["waiter", "restaurant_admin"])) {
      return;
    }

    const user = Auth.getUser();
    this.restaurantId = user.restaurant_id || 1;

    await this.loadFloorData();
    this.initWebSocket();
    // Poll backup every 15s
    setInterval(() => this.loadFloorData(), 15000);
  },

  initWebSocket() {
    this.ws = new SmartDineSocket(this.restaurantId, {
      role: "waiter"
    });

    this.ws.on("waiter_called", (data) => {
      showToast(`🚨 Table ${data.table_number}: ${data.call_type.toUpperCase()} requested!`, "warning");
      this.loadFloorData();
    });

    this.ws.on("bill_requested", (data) => {
      showToast(`🧾 Table ${data.table_number}: Bill requested!`, "info");
      this.loadFloorData();
    });

    this.ws.on("order_ready", (data) => {
      showToast(`🔔 Food READY for Table ${data.table_number}! Please serve.`, "success");
      this.loadFloorData();
    });

    this.ws.on("new_order", () => this.loadFloorData());
    this.ws.on("payment_completed", () => this.loadFloorData());
    this.ws.on("table_status_updated", () => this.loadFloorData());
  },

  async loadFloorData() {
    try {
      const [tablesData, callsData] = await Promise.all([
        API.get("/api/waiter/tables"),
        API.get("/api/waiter/calls")
      ]);

      this.tables = tablesData;
      this.calls = callsData;

      this.renderFloorPlan();
      this.renderPendingCalls();
    } catch (err) {
      console.error("Error loading floor data:", err);
    }
  },

  renderFloorPlan() {
    const grid = document.getElementById("floor-plan-grid");
    if (!grid) return;

    if (this.tables.length === 0) {
      grid.innerHTML = `<p style="color: var(--text-muted);">No tables found.</p>`;
      return;
    }

    let html = "";
    this.tables.forEach((t) => {
      let statusColorBadge = "badge-available";
      let statusText = t.status.toUpperCase();

      if (t.status === "needs_assistance") {
        statusText = `ALERT: ${t.call_type ? t.call_type.toUpperCase() : 'ASSISTANCE'}`;
      }

      html += `
        <div class="floor-table-card status-${t.status}" onclick="WaiterApp.openTableModal(${t.id})">
          <div class="table-card-top">
            <span class="table-number-label">${t.table_number}</span>
            <span class="badge badge-${t.status}">${statusText}</span>
          </div>
          <div class="table-meta">
            <span>👥 Capacity: ${t.capacity}</span> • <span>${t.floor}</span>
          </div>
          <div class="table-orders-badge">
            <span>Active Orders</span>
            <span style="font-weight: 800; color: var(--primary);">${t.active_orders_count}</span>
          </div>
        </div>
      `;
    });

    grid.innerHTML = html;
  },

  renderPendingCalls() {
    const banner = document.getElementById("pending-calls-banner");
    const container = document.getElementById("pending-calls-list");
    if (!banner || !container) return;

    if (this.calls.length === 0) {
      banner.style.display = "none";
      return;
    }

    banner.style.display = "block";
    let html = "";
    this.calls.forEach((c) => {
      html += `
        <div style="background-color: var(--bg-surface); border: 1px solid var(--danger); border-radius: var(--radius-md); padding: 0.75rem 1rem; display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.5rem;">
          <div>
            <span style="font-weight: 800; color: #FFFFFF;">Table ${c.table_number || ''}</span>
            <span class="badge badge-cancelled" style="margin-left: 0.5rem;">${c.call_type.toUpperCase()}</span>
          </div>
          <div style="display: flex; gap: 0.5rem;">
            <button class="btn btn-secondary btn-sm" onclick="WaiterApp.acknowledgeCall(${c.id})">
              Acknowledge
            </button>
            <button class="btn btn-success btn-sm" onclick="WaiterApp.completeCall(${c.id})">
              Done ✓
            </button>
          </div>
        </div>
      `;
    });

    container.innerHTML = html;
  },

  async acknowledgeCall(callId) {
    try {
      await API.put(`/api/waiter/calls/${callId}/acknowledge`);
      showToast("Call acknowledged", "info");
      this.loadFloorData();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  async completeCall(callId) {
    try {
      await API.put(`/api/waiter/calls/${callId}/complete`);
      showToast("Call resolved", "success");
      this.loadFloorData();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  openTableModal(tableId) {
    const table = this.tables.find((t) => t.id === tableId);
    if (!table) return;
    this.selectedTable = table;

    document.getElementById("modal-table-title").textContent = `${table.table_number} (${table.floor})`;
    document.getElementById("modal-table-status").textContent = `Status: ${table.status.toUpperCase()}`;

    // Render orders
    const ordersContainer = document.getElementById("modal-table-orders");
    if (table.orders.length === 0) {
      ordersContainer.innerHTML = `<p style="color: var(--text-muted); font-size: 0.85rem;">No active orders on this table.</p>`;
    } else {
      ordersContainer.innerHTML = table.orders.map((o) => `
        <div style="display: flex; justify-content: space-between; align-items: center; padding: 0.6rem 0; border-bottom: 1px solid var(--border-color);">
          <div>
            <div style="font-weight: 700;">${o.order_number}</div>
            <div style="font-size: 0.8rem; color: var(--text-muted);">Amount: ₹${o.total_amount.toFixed(2)} • ${o.payment_status.toUpperCase()}</div>
          </div>
          <div>
            ${o.status === 'ready' ? `
              <button class="btn btn-success btn-sm" onclick="WaiterApp.serveOrder(${o.id})">
                Serve Food ✓
              </button>
            ` : `
              <span class="badge badge-${o.status}">${o.status}</span>
            `}
          </div>
        </div>
      `).join('');
    }

    const modal = document.getElementById("table-detail-modal");
    if (modal) modal.classList.add("active");
  },

  closeTableModal() {
    const modal = document.getElementById("table-detail-modal");
    if (modal) modal.classList.remove("active");
    this.selectedTable = null;
  },

  async serveOrder(orderId) {
    try {
      await API.post(`/api/waiter/orders/${orderId}/serve`);
      showToast("Order marked as served to table!", "success");
      this.closeTableModal();
      this.loadFloorData();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  async resetTableClean() {
    if (!this.selectedTable) return;
    try {
      await API.post(`/api/waiter/tables/${this.selectedTable.id}/reset`);
      showToast(`Table ${this.selectedTable.table_number} marked clean & available!`, "success");
      this.closeTableModal();
      this.loadFloorData();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  async changeStatus(newStatus) {
    if (!this.selectedTable) return;
    try {
      await API.put(`/api/tables/${this.selectedTable.id}/status`, { status: newStatus });
      showToast(`Table ${this.selectedTable.table_number} marked as ${newStatus.toUpperCase()}`, "success");
      this.closeTableModal();
      this.loadFloorData();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  async openReservationsModal() {
    try {
      const reservations = await API.get("/api/reservations");
      const container = document.getElementById("waiter-reservations-list");
      if (container) {
        if (!reservations || reservations.length === 0) {
          container.innerHTML = `<p style="color: var(--text-muted); text-align: center; padding: 1.5rem;">No table reservations booked yet.</p>`;
        } else {
          container.innerHTML = reservations.map(r => `
            <div style="background: var(--bg-surface-elevated); border: 1px solid var(--border-color); border-radius: var(--radius-md); padding: 0.85rem; margin-bottom: 0.75rem;">
              <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.35rem;">
                <div>
                  <b style="color: #FFFFFF; font-size: 1rem;">${r.customer_name}</b>
                  <span style="font-size: 0.8rem; color: var(--primary); margin-left: 0.5rem;">(${r.booking_code})</span>
                </div>
                <span class="badge badge-${r.status}">${r.status.toUpperCase()}</span>
              </div>
              <div style="font-size: 0.825rem; color: var(--text-muted); margin-bottom: 0.5rem;">
                📞 ${r.customer_phone} • 👥 ${r.guests_count} Guests • 📅 ${r.reservation_date} at ${r.reservation_time}
                ${r.table_number ? `• <b>${r.table_number}</b>` : ''}
              </div>
              ${r.special_requests ? `<div style="font-size: 0.78rem; color: #F59E0B; margin-bottom: 0.5rem;">Note: ${r.special_requests}</div>` : ''}
              ${r.status === 'confirmed' ? `
                <div style="display: flex; gap: 0.5rem;">
                  <button class="btn btn-success btn-sm" onclick="WaiterApp.seatReservation(${r.id})">Seat Guests ✓</button>
                  <button class="btn btn-danger btn-sm" onclick="WaiterApp.cancelReservation(${r.id})">Cancel</button>
                </div>
              ` : ''}
            </div>
          `).join('');
        }
      }
      document.getElementById("waiter-reservations-modal").classList.add("active");
    } catch (err) {
      showToast("Error loading reservations: " + err.message, "error");
    }
  },

  closeReservationsModal() {
    document.getElementById("waiter-reservations-modal").classList.remove("active");
  },

  async seatReservation(resId) {
    try {
      await API.put(`/api/reservations/${resId}/status`, { status: "seated" });
      showToast("Guests seated! Table marked as occupied.", "success");
      this.closeReservationsModal();
      this.loadFloorData();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  async cancelReservation(resId) {
    if (!confirm("Cancel this reservation?")) return;
    try {
      await API.put(`/api/reservations/${resId}/status`, { status: "cancelled" });
      showToast("Reservation cancelled", "info");
      this.openReservationsModal();
      this.loadFloorData();
    } catch (err) {
      showToast(err.message, "error");
    }
  }
};
