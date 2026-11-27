/**
 * SmartDine Kitchen Display System (KDS) Logic
 */

const KitchenApp = {
  restaurantId: null,
  orders: [],
  ws: null,
  activeFilter: "active", // active or completed
  timerInterval: null,

  async init() {
    if (!Auth.requireAuth(["kitchen_staff", "restaurant_admin"])) {
      return;
    }

    const user = Auth.getUser();
    this.restaurantId = user.restaurant_id || 1;

    // Start live clock
    this.startClock();
    // Load orders
    await this.loadOrders();
    // Connect WebSocket
    this.initWebSocket();
    // Start ticket timers loop
    this.startTicketTimers();
  },

  startClock() {
    const clockEl = document.getElementById("kds-clock");
    const update = () => {
      if (clockEl) {
        const now = new Date();
        clockEl.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      }
    };
    update();
    setInterval(update, 1000);
  },

  initWebSocket() {
    this.ws = new SmartDineSocket(this.restaurantId, {
      role: "kitchen_staff"
    });

    this.ws.on("new_order", (data) => {
      showToast(`🔔 New Order #${data.order_number} for ${data.table_number || 'Table'}!`, "info");
      this.loadOrders();
    });

    this.ws.on("order_cancelled", (data) => {
      this.loadOrders();
    });
  },

  async loadOrders() {
    try {
      this.orders = await API.get("/api/kitchen/orders");
      this.renderOrders();
      this.updatePillCounts();
    } catch (err) {
      showToast("Error loading kitchen tickets: " + err.message, "error");
    }
  },

  updatePillCounts() {
    const activeCount = this.orders.filter(o => o.status !== "completed" && o.status !== "cancelled").length;
    const countEl = document.getElementById("kds-active-count");
    if (countEl) countEl.textContent = `${activeCount} Active`;
  },

  startTicketTimers() {
    if (this.timerInterval) clearInterval(this.timerInterval);
    this.timerInterval = setInterval(() => {
      document.querySelectorAll(".ticket-timer").forEach((timerEl) => {
        const createdAt = timerEl.dataset.created;
        if (!createdAt) return;
        const diffMs = Date.now() - new Date(createdAt).getTime();
        const mins = Math.floor(diffMs / 60000);
        const secs = Math.floor((diffMs % 60000) / 1000);
        timerEl.textContent = `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
        
        // Highlight urgent tickets > 20 mins
        if (mins >= 20) {
          timerEl.classList.add("urgent");
        }
      });
    }, 1000);
  },

  renderOrders() {
    const container = document.getElementById("kds-tickets-container");
    if (!container) return;

    if (this.orders.length === 0) {
      container.innerHTML = `
        <div style="grid-column: 1 / -1; text-align: center; padding: 4rem 1rem; color: var(--text-muted);">
          <div style="font-size: 3.5rem; margin-bottom: 1rem;">🍳</div>
          <h3>All Caught Up!</h3>
          <p>No pending kitchen tickets. New orders will appear here instantly via WebSockets.</p>
        </div>
      `;
      return;
    }

    let html = "";
    this.orders.forEach((o) => {
      const isPending = o.status === "pending";
      const isPreparing = o.status === "preparing";
      const isReady = o.status === "ready";

      let statusBadgeClass = "badge-pending";
      if (isPreparing) statusBadgeClass = "badge-preparing";
      if (isReady) statusBadgeClass = "badge-ready";

      // Items list
      let itemsHtml = "";
      o.items.forEach((it) => {
        const spiceClass = `spice-${it.spice_level || 'Medium'}`;
        const isItemReady = it.status === "ready";
        
        itemsHtml += `
          <div class="ticket-item-row ${isItemReady ? 'item-ready' : ''}" onclick="KitchenApp.toggleItemReady(${o.id}, ${it.id}, '${isItemReady ? 'pending' : 'ready'}')">
            <span class="ticket-item-qty">${it.quantity}x</span>
            <div class="ticket-item-info">
              <div class="ticket-item-name">${it.item_name}</div>
              ${it.variant_name ? `<div class="ticket-item-variant">${it.variant_name}</div>` : ''}
              <span class="ticket-item-spice ${spiceClass}">${it.spice_level || 'Medium'}</span>
              ${it.addons?.length ? `<div class="ticket-item-addons">+ ${it.addons.map(a => a.addon_name).join(', ')}</div>` : ''}
              ${it.special_instructions ? `<div style="font-size: 0.75rem; color: #F59E0B; margin-top: 0.2rem;">Note: ${it.special_instructions}</div>` : ''}
            </div>
            <input type="checkbox" ${isItemReady ? 'checked' : ''} style="cursor: pointer; width: 18px; height: 18px; accent-color: var(--primary);" />
          </div>
        `;
      });

      // Action buttons based on status
      let actionButtons = "";
      if (isPending) {
        actionButtons = `
          <button class="btn btn-secondary btn-sm" onclick="KitchenApp.promptReject(${o.id})" style="flex: 1;">
            Reject
          </button>
          <button class="btn btn-primary btn-sm" onclick="KitchenApp.acceptOrder(${o.id})" style="flex: 2;">
            Accept (20m)
          </button>
        `;
      } else if (o.status === "accepted") {
        actionButtons = `
          <button class="btn btn-primary btn-sm btn-block" onclick="KitchenApp.startPreparing(${o.id})">
            Start Cooking 🔥
          </button>
        `;
      } else if (isPreparing) {
        actionButtons = `
          <button class="btn btn-success btn-sm btn-block" onclick="KitchenApp.markReady(${o.id})">
            Mark Ready for Serving 🔔
          </button>
        `;
      } else if (isReady) {
        actionButtons = `
          <div style="width: 100%; text-align: center; color: var(--purple); font-weight: 700; font-size: 0.85rem;">
            Ready for Waiter Pickup
          </div>
        `;
      }

      html += `
        <div class="kds-ticket ticket-${o.status}">
          <div class="ticket-header">
            <div>
              <div class="ticket-table-name">${o.table_number ? `Table ${o.table_number}` : 'Takeaway'}</div>
              <div style="font-size: 0.75rem; color: var(--text-muted);">${o.order_number}</div>
            </div>
            <div class="ticket-timer" data-created="${o.created_at}">00:00</div>
          </div>
          <div class="ticket-body">
            ${o.special_instructions ? `
              <div class="ticket-notes">
                <b>Table Note:</b> ${o.special_instructions}
              </div>
            ` : ''}
            <div class="ticket-items-list">
              ${itemsHtml}
            </div>
          </div>
          <div class="ticket-footer">
            ${actionButtons}
          </div>
        </div>
      `;
    });

    container.innerHTML = html;
  },

  async acceptOrder(orderId) {
    try {
      await API.post(`/api/kitchen/orders/${orderId}/accept`, { prep_time: 20 });
      showToast("Order accepted!", "success");
      this.loadOrders();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  async startPreparing(orderId) {
    try {
      await API.post(`/api/kitchen/orders/${orderId}/start-preparing`);
      showToast("Order marked as preparing", "info");
      this.loadOrders();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  async markReady(orderId) {
    try {
      await API.post(`/api/kitchen/orders/${orderId}/ready`);
      showToast("Order marked READY! Waiters notified.", "success");
      this.loadOrders();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  async toggleItemReady(orderId, itemId, newStatus) {
    try {
      await API.put(`/api/orders/${orderId}/items/${itemId}/status`, { status: newStatus });
      this.loadOrders();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  promptReject(orderId) {
    const reason = prompt("Enter rejection reason for customer and management records:");
    if (!reason) return;
    this.rejectOrder(orderId, reason);
  },

  async rejectOrder(orderId, reason) {
    try {
      await API.post(`/api/kitchen/orders/${orderId}/reject`, { reason });
      showToast("Order rejected.", "warning");
      this.loadOrders();
    } catch (err) {
      showToast(err.message, "error");
    }
  }
};
