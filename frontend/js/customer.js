/**
 * SmartDine Customer Digital Menu & Ordering System
 */

const CustomerApp = {
  token: null,
  restaurant: null,
  table: null,
  settings: null,
  categories: [],
  dishes: [],
  activeCategory: null,
  dietFilter: "all", // all, veg, nonveg, bestseller
  searchQuery: "",
  
  cart: [],
  appliedCoupon: null,
  currentDishForCustomization: null,
  ws: null,

  async init() {
    // 1. Extract QR token from URL
    const urlParams = new URLSearchParams(window.location.search);
    this.token = urlParams.get("token");
    const isPreview = urlParams.get("preview") === "1" || !!localStorage.getItem("smartdine_token");

    if (!this.token && isPreview) {
      try {
        const tables = await API.get("/api/qr/tables");
        if (Array.isArray(tables) && tables.length > 0) {
          this.token = tables[0].qr_code_token;
        }
      } catch (e) {}
    }

    if (!this.token) {
      this.showInvalidState("No table QR code detected. Please scan a valid SmartDine QR code at your table or select a table below.");
      return;
    }

    // 2. Validate QR Token with Backend
    try {
      const data = await API.get(`/api/qr/validate/${this.token}`);
      this.restaurant = data.restaurant;
      this.table = data.table;
      this.settings = data.settings;

      this.renderHeader();
      this.loadCart();
      await this.loadMenu();
      this.initWebSocket();
    } catch (err) {
      this.showInvalidState(err.message || "Invalid or expired table QR code.");
    }
  },

  async showInvalidState(message) {
    const appEl = document.getElementById("customer-app-root");
    if (appEl) {
      let tableButtonsHtml = `<a href="/" class="btn btn-primary" style="display: inline-block;">Return to Home</a>`;
      try {
        const tables = await API.get("/api/qr/tables");
        if (Array.isArray(tables) && tables.length > 0) {
          tableButtonsHtml = `
            <div style="display: flex; gap: 0.65rem; justify-content: center; flex-wrap: wrap;">
              ${tables.slice(0, 4).map(t => `
                <a href="/customer/menu.html?token=${encodeURIComponent(t.qr_code_token)}" class="btn btn-primary" style="display: inline-block;">
                  Open ${t.table_number} Menu
                </a>
              `).join("")}
            </div>
          `;
        }
      } catch (e) {}
      appEl.innerHTML = `
        <div style="padding: 3rem 1.5rem; text-align: center;">
          <div style="font-size: 3.5rem; margin-bottom: 1rem;">🍽️</div>
          <h2 style="margin-bottom: 0.5rem; color: #FFFFFF;">Table QR Required</h2>
          <p style="margin-bottom: 1.5rem; color: #92949C;">${message}</p>
          ${tableButtonsHtml}
        </div>
      `;
    }
  },

  renderHeader() {
    const nameEl = document.getElementById("restaurant-name");
    const tableEl = document.getElementById("table-badge");
    const addressEl = document.getElementById("restaurant-address");

    if (nameEl) nameEl.textContent = this.restaurant.name;
    if (tableEl) tableEl.textContent = `${this.table.table_number} • ${this.table.floor}`;
    if (addressEl) addressEl.textContent = this.restaurant.address || "";

    this.updateCustomerHeader();

    // Check if customer details are missing on first visit
    if (!localStorage.getItem("smartdine_customer_name")) {
      setTimeout(() => this.openCustomerModal(), 600);
    }

    document.title = `${this.table.table_number} | ${this.restaurant.name} - SmartDine`;
  },

  openCustomerModal() {
    const nameInput = document.getElementById("cust-modal-name");
    const phoneInput = document.getElementById("cust-modal-phone");
    const emailInput = document.getElementById("cust-modal-email");
    if (nameInput) nameInput.value = localStorage.getItem("smartdine_customer_name") || "";
    if (phoneInput) phoneInput.value = localStorage.getItem("smartdine_customer_phone") || "";
    if (emailInput) emailInput.value = localStorage.getItem("smartdine_customer_email") || "";
    const modal = document.getElementById("customer-info-modal");
    if (modal) modal.classList.add("active");
  },

  closeCustomerModal() {
    const modal = document.getElementById("customer-info-modal");
    if (modal) modal.classList.remove("active");
  },

  async saveCustomerDetails() {
    const nameInput = document.getElementById("cust-modal-name");
    const phoneInput = document.getElementById("cust-modal-phone");
    const emailInput = document.getElementById("cust-modal-email");

    const name = nameInput ? nameInput.value.trim() : "";
    const phone = phoneInput ? phoneInput.value.trim() : "";
    const email = emailInput ? emailInput.value.trim() : "";

    if (!name) {
      showToast("Please enter your name", "warning");
      return;
    }
    if (!phone) {
      showToast("Please enter your mobile number for your bill & SMS receipt", "warning");
      return;
    }

    localStorage.setItem("smartdine_customer_name", name);
    localStorage.setItem("smartdine_customer_phone", phone);
    if (email) {
      localStorage.setItem("smartdine_customer_email", email);
    } else {
      localStorage.removeItem("smartdine_customer_email");
    }

    this.updateCustomerHeader();
    this.closeCustomerModal();
    showToast(`Welcome, ${name}! Your details have been saved for this table.`, "success");

    // Sync to backend session
    try {
      await API.post(`/api/tables/session-customer/${this.token}`, {
        customer_name: name,
        customer_phone: phone,
        customer_email: email || null
      });
    } catch (err) {
      console.error("Session sync:", err);
    }
  },

  updateCustomerHeader() {
    const display = document.getElementById("customer-name-display");
    const savedName = localStorage.getItem("smartdine_customer_name");
    if (display) {
      display.textContent = savedName || "Guest";
    }
  },

  initWebSocket() {
    if (this.restaurant) {
      this.ws = new SmartDineSocket(this.restaurant.id, {
        role: "guest",
        tableId: this.table.id,
        identifier: this.token
      });

      this.ws.on("new_order", () => {
        // Notification
      });
      this.ws.on("order_ready", (data) => {
        showToast("Your food is ready! The waiter is on the way.", "success");
      });
      this.ws.on("order_served", (data) => {
        showToast("Food served. Enjoy your meal!", "success");
      });
    }
  },

  async loadMenu() {
    try {
      this.categories = await API.get("/api/categories", { table_token: this.token });
      this.dishes = await API.get("/api/menu", { table_token: this.token });

      this.renderCategories();
      this.renderDishes();
    } catch (err) {
      showToast("Error loading digital menu: " + err.message, "error");
    }
  },

  renderCategories() {
    const container = document.getElementById("categories-slider");
    if (!container) return;

    let html = `
      <button class="category-tab ${!this.activeCategory ? 'active' : ''}" onclick="CustomerApp.selectCategory(null)">
        All Specialties
      </button>
    `;

    this.categories.forEach((cat) => {
      const isActive = this.activeCategory === cat.id ? "active" : "";
      html += `
        <button class="category-tab ${isActive}" onclick="CustomerApp.selectCategory(${cat.id})">
          ${cat.name}
        </button>
      `;
    });

    container.innerHTML = html;
  },

  selectCategory(categoryId) {
    this.activeCategory = categoryId;
    this.renderCategories();
    this.renderDishes();
  },

  setDietFilter(type) {
    this.dietFilter = type;
    document.querySelectorAll(".filter-chip").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.filter === type);
    });
    this.renderDishes();
  },

  onSearch(query) {
    this.searchQuery = query.toLowerCase().trim();
    this.renderDishes();
  },

  renderDishes() {
    const container = document.getElementById("dishes-container");
    if (!container) return;

    let filtered = this.dishes.filter((dish) => {
      if (this.activeCategory && dish.category_id !== this.activeCategory) return false;
      if (this.dietFilter === "veg" && !dish.is_veg) return false;
      if (this.dietFilter === "nonveg" && dish.is_veg) return false;
      if (this.dietFilter === "bestseller" && !dish.is_bestseller) return false;
      if (this.searchQuery && !dish.name.toLowerCase().includes(this.searchQuery) && !dish.description?.toLowerCase().includes(this.searchQuery)) {
        return false;
      }
      return true;
    });

    if (filtered.length === 0) {
      container.innerHTML = `
        <div style="padding: 2.5rem 1rem; text-align: center; color: var(--text-muted);">
          <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">🔍</div>
          <h4>No matching dishes found</h4>
          <p style="font-size: 0.85rem;">Try adjusting your search or category filter</p>
        </div>
      `;
      return;
    }

    const curr = this.restaurant?.currency_symbol || "₹";

    let html = `<div class="food-list">`;
    filtered.forEach((dish) => {
      const isVegBadge = dish.is_veg ? '<span class="badge-veg"></span>' : '<span class="badge-nonveg"></span>';
      const bestsellerBadge = dish.is_bestseller ? '<span class="bestseller-star">★ Bestseller</span>' : '';
      const img = dish.image_url || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400";
      const addonsBadge = dish.addons && dish.addons.length > 0 
        ? `<div class="food-addons-badge">✨ ${dish.addons.length} Add-on${dish.addons.length > 1 ? 's' : ''} available</div>` 
        : '';

      html += `
        <div class="food-card ${!dish.is_available ? 'unavailable' : ''}">
          <div class="food-details">
            <div>
              <div class="food-header">
                ${isVegBadge}
                <span class="food-title">${dish.name}</span>
                ${bestsellerBadge}
              </div>
              <p class="food-desc">${dish.description || ''}</p>
              ${addonsBadge}
            </div>
            <div class="food-price-row">
              <span class="food-price">${curr}${parseFloat(dish.base_price).toFixed(2)}</span>
              <span class="food-prep-time">⏱ ${dish.preparation_time_minutes}m</span>
            </div>
          </div>
          <div class="food-image-wrapper">
            <img src="${img}" alt="${dish.name}" class="food-img" loading="lazy" onerror="this.src='https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400'" />
            <button class="btn-add-food" onclick="CustomerApp.openCustomizationModal(${dish.id})">
              ADD +
            </button>
          </div>
        </div>
      `;
    });
    html += `</div>`;

    container.innerHTML = html;
  },

  openCustomizationModal(dishId) {
    const dish = this.dishes.find((d) => d.id === dishId);
    if (!dish) return;
    this.currentDishForCustomization = {
      ...dish,
      selectedVariant: dish.variants?.find((v) => v.is_default) || dish.variants?.[0] || null,
      selectedSpice: "Medium",
      selectedAddons: [],
      specialInstructions: "",
      quantity: 1
    };

    this.renderCustomizationModal();
    const modal = document.getElementById("dish-custom-modal");
    if (modal) modal.classList.add("active");
  },

  renderCustomizationModal() {
    const d = this.currentDishForCustomization;
    if (!d) return;

    const curr = this.restaurant?.currency_symbol || "₹";
    const modalContent = document.getElementById("dish-custom-content");
    if (!modalContent) return;

    // Variants HTML
    let variantsHtml = "";
    if (d.variants && d.variants.length > 0) {
      variantsHtml = `
        <div class="option-group-title">
          <span>Choose Portion Size</span>
          <span style="font-size: 0.75rem; color: var(--primary);">Required</span>
        </div>
        <div class="option-pill-grid">
          ${d.variants.map((v) => {
            const isSelected = d.selectedVariant?.id === v.id;
            const adj = parseFloat(v.price_adjustment) !== 0
              ? ` (${v.price_adjustment > 0 ? '+' : ''}${curr}${Math.abs(v.price_adjustment)})`
              : '';
            return `
              <div class="option-pill ${isSelected ? 'active' : ''}" onclick="CustomerApp.selectVariant(${v.id})">
                ${v.name}${adj}
              </div>
            `;
          }).join('')}
        </div>
      `;
    }

    // Spice Levels
    const spices = ["Mild", "Medium", "Hot", "Inferno"];
    const spiceHtml = `
      <div class="option-group-title">
        <span>Spice Preference</span>
        <span style="font-size: 0.75rem; color: var(--text-muted);">Optional</span>
      </div>
      <div class="option-pill-grid">
        ${spices.map((s) => {
          const isSelected = d.selectedSpice === s;
          return `
            <div class="option-pill ${isSelected ? 'active' : ''}" onclick="CustomerApp.selectSpice('${s}')">
              ${s}
            </div>
          `;
        }).join('')}
      </div>
    `;

    // Add-ons HTML
    let addonsHtml = "";
    if (d.addons && d.addons.length > 0) {
      addonsHtml = `
        <div class="option-group-title">
          <span>Extra Add-ons</span>
          <span style="font-size: 0.75rem; color: var(--text-muted);">Select any</span>
        </div>
        <div>
          ${d.addons.map((a) => {
            const isSelected = d.selectedAddons.some((sel) => sel.id === a.id);
            return `
              <div class="addon-checkbox-row ${isSelected ? 'selected' : ''}" onclick="CustomerApp.toggleAddon(${a.id})">
                <span style="font-size: 0.875rem;">${isSelected ? '☑' : '☐'} ${a.name}</span>
                <span style="font-weight: 700; color: var(--primary); font-size: 0.85rem;">+${curr}${parseFloat(a.price).toFixed(2)}</span>
              </div>
            `;
          }).join('')}
        </div>
      `;
    }

    // Calculate current item total
    let unitTotal = parseFloat(d.base_price);
    if (d.selectedVariant) {
      unitTotal += parseFloat(d.selectedVariant.price_adjustment || 0);
    }
    d.selectedAddons.forEach((a) => {
      unitTotal += parseFloat(a.price);
    });
    const itemSubtotal = (unitTotal * d.quantity).toFixed(2);

    modalContent.innerHTML = `
      <img src="${d.image_url || 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600'}" alt="${d.name}" class="custom-dish-banner" />
      <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.5rem;">
        <div>
          <h3 style="color: #FFFFFF; font-size: 1.25rem;">${d.name}</h3>
          <p style="font-size: 0.85rem; color: var(--text-muted);">${d.description || ''}</p>
        </div>
      </div>
      
      ${variantsHtml}
      ${spiceHtml}
      ${addonsHtml}

      <div class="option-group-title">
        <span>Cooking Instructions</span>
      </div>
      <input type="text" id="special-instructions-input" class="form-control" placeholder="e.g. Less oil, allergies, sauce on the side..." value="${d.specialInstructions || ''}" oninput="CustomerApp.currentDishForCustomization.specialInstructions = this.value" />

      <div style="display: flex; align-items: center; justify-content: space-between; margin-top: 1.5rem; padding-top: 1rem; border-top: 1px solid var(--border-color);">
        <div class="stepper">
          <button class="stepper-btn" onclick="CustomerApp.adjustCustomQuantity(-1)">-</button>
          <span class="stepper-value">${d.quantity}</span>
          <button class="stepper-btn" onclick="CustomerApp.adjustCustomQuantity(1)">+</button>
        </div>

        <button class="btn btn-primary" onclick="CustomerApp.confirmAddToCart()" style="flex: 1; margin-left: 1rem;">
          Add to Cart • ${curr}${itemSubtotal}
        </button>
      </div>
    `;
  },

  selectVariant(variantId) {
    if (!this.currentDishForCustomization) return;
    const v = this.currentDishForCustomization.variants.find((item) => item.id === variantId);
    if (v) {
      this.currentDishForCustomization.selectedVariant = v;
      this.renderCustomizationModal();
    }
  },

  selectSpice(spice) {
    if (!this.currentDishForCustomization) return;
    this.currentDishForCustomization.selectedSpice = spice;
    this.renderCustomizationModal();
  },

  toggleAddon(addonId) {
    if (!this.currentDishForCustomization) return;
    const d = this.currentDishForCustomization;
    const existingIdx = d.selectedAddons.findIndex((a) => a.id === addonId);
    if (existingIdx > -1) {
      d.selectedAddons.splice(existingIdx, 1);
    } else {
      const addon = d.addons.find((a) => a.id === addonId);
      if (addon) d.selectedAddons.push(addon);
    }
    this.renderCustomizationModal();
  },

  adjustCustomQuantity(delta) {
    if (!this.currentDishForCustomization) return;
    const newQty = this.currentDishForCustomization.quantity + delta;
    if (newQty >= 1 && newQty <= 20) {
      this.currentDishForCustomization.quantity = newQty;
      this.renderCustomizationModal();
    }
  },

  closeCustomModal() {
    const modal = document.getElementById("dish-custom-modal");
    if (modal) modal.classList.remove("active");
    this.currentDishForCustomization = null;
  },

  confirmAddToCart() {
    const d = this.currentDishForCustomization;
    if (!d) return;

    let unitPrice = parseFloat(d.base_price);
    if (d.selectedVariant) {
      unitPrice += parseFloat(d.selectedVariant.price_adjustment || 0);
    }
    d.selectedAddons.forEach((a) => {
      unitPrice += parseFloat(a.price);
    });

    const cartItem = {
      cartItemId: `${d.id}_${d.selectedVariant?.id || 0}_${Date.now()}`,
      menu_item_id: d.id,
      name: d.name,
      variant_id: d.selectedVariant?.id || null,
      variant_name: d.selectedVariant?.name || null,
      unit_price: unitPrice,
      quantity: d.quantity,
      spice_level: d.selectedSpice,
      special_instructions: d.specialInstructions,
      addon_ids: d.selectedAddons.map((a) => a.id),
      addon_names: d.selectedAddons.map((a) => a.name),
      subtotal: unitPrice * d.quantity
    };

    this.cart.push(cartItem);
    this.saveCart();
    this.closeCustomModal();
    this.renderCartBar();
    showToast(`Added ${d.name} to cart!`, "success");
  },

  saveCart() {
    localStorage.setItem(`smartdine_cart_${this.token}`, JSON.stringify(this.cart));
  },

  loadCart() {
    const saved = localStorage.getItem(`smartdine_cart_${this.token}`);
    if (saved) {
      try {
        this.cart = JSON.parse(saved);
      } catch (e) {
        this.cart = [];
      }
    }
    this.renderCartBar();
  },

  renderCartBar() {
    const bar = document.getElementById("bottom-cart-bar");
    if (!bar) return;

    const count = this.cart.reduce((sum, it) => sum + it.quantity, 0);
    const curr = this.restaurant?.currency_symbol || "₹";
    const subtotal = this.cart.reduce((sum, it) => sum + (it.unit_price * it.quantity), 0);

    if (count > 0) {
      bar.style.display = "flex";
      document.getElementById("cart-count-text").textContent = `${count} ${count === 1 ? 'item' : 'items'}`;
      document.getElementById("cart-total-text").textContent = `${curr}${subtotal.toFixed(2)}`;
    } else {
      bar.style.display = "none";
    }
  },

  openCartModal() {
    this.renderCartDrawer();
    const modal = document.getElementById("cart-drawer-modal");
    if (modal) modal.classList.add("active");
  },

  closeCartModal() {
    const modal = document.getElementById("cart-drawer-modal");
    if (modal) modal.classList.remove("active");
  },

  async renderCartDrawer() {
    const container = document.getElementById("cart-drawer-items");
    const summaryContainer = document.getElementById("cart-drawer-summary");
    if (!container || !summaryContainer) return;

    const curr = this.restaurant?.currency_symbol || "₹";

    if (this.cart.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 2rem 1rem; color: var(--text-muted);">
          <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">🛒</div>
          <p>Your cart is empty. Tap any dish to begin!</p>
        </div>
      `;
      summaryContainer.innerHTML = "";
      return;
    }

    // Render Items
    let itemsHtml = "";
    this.cart.forEach((it, idx) => {
      itemsHtml += `
        <div style="display: flex; justify-content: space-between; align-items: flex-start; padding: 0.75rem 0; border-bottom: 1px solid var(--border-color);">
          <div style="flex: 1;">
            <div style="font-weight: 700; color: #FFFFFF;">${it.name}</div>
            <div style="font-size: 0.78rem; color: var(--text-muted);">
              ${it.variant_name ? it.variant_name + ' • ' : ''}Spice: ${it.spice_level}
              ${it.addon_names?.length ? ' • Extra: ' + it.addon_names.join(', ') : ''}
            </div>
            <div style="font-size: 0.9rem; font-weight: 700; color: var(--primary); margin-top: 0.25rem;">
              ${curr}${(it.unit_price * it.quantity).toFixed(2)}
            </div>
          </div>
          <div class="stepper">
            <button class="stepper-btn" onclick="CustomerApp.changeCartQuantity(${idx}, -1)">-</button>
            <span class="stepper-value">${it.quantity}</span>
            <button class="stepper-btn" onclick="CustomerApp.changeCartQuantity(${idx}, 1)">+</button>
          </div>
        </div>
      `;
    });
    container.innerHTML = itemsHtml;

    // Fetch verified server calculations
    try {
      const calculation = await API.post("/api/orders/calculate", {
        table_token: this.token,
        coupon_code: this.appliedCoupon,
        items: this.cart.map((c) => ({
          menu_item_id: c.menu_item_id,
          variant_id: c.variant_id,
          quantity: c.quantity,
          spice_level: c.spice_level,
          addon_ids: c.addon_ids,
          special_instructions: c.special_instructions
        }))
      });

      let couponBadge = "";
      if (this.appliedCoupon) {
        couponBadge = `
          <div style="background: rgba(34, 197, 94, 0.15); border: 1px dashed var(--success); padding: 0.4rem 0.75rem; border-radius: var(--radius-sm); font-size: 0.8rem; color: var(--success); margin: 0.75rem 0; display: flex; justify-content: space-between;">
            <span>${calculation.applied_coupon_message || 'Coupon Applied'}</span>
            <button onclick="CustomerApp.removeCoupon()" style="background: transparent; color: var(--danger); font-weight: 700;">Remove</button>
          </div>
        `;
      }

      summaryContainer.innerHTML = `
        <div style="margin: 1rem 0;">
          <div style="display: flex; gap: 0.5rem; margin-bottom: 0.5rem;">
            <input type="text" id="coupon-code-input" class="form-control" placeholder="Promo code (e.g. WELCOME20)" value="${this.appliedCoupon || ''}" style="text-transform: uppercase;" />
            <button class="btn btn-secondary" onclick="CustomerApp.applyCoupon()">Apply</button>
          </div>
          ${couponBadge}
        </div>

        <div class="bill-row">
          <span>Subtotal</span>
          <span>${curr}${parseFloat(calculation.subtotal).toFixed(2)}</span>
        </div>
        ${calculation.discount_amount > 0 ? `
          <div class="bill-row" style="color: var(--success);">
            <span>Coupon Discount</span>
            <span>-${curr}${parseFloat(calculation.discount_amount).toFixed(2)}</span>
          </div>
        ` : ''}
        <div class="bill-row">
          <span>GST (${calculation.gst_percentage}%)</span>
          <span>${curr}${parseFloat(calculation.gst_amount).toFixed(2)}</span>
        </div>
        <div class="bill-row">
          <span>Service Charge (${calculation.service_charge_percentage}%)</span>
          <span>${curr}${parseFloat(calculation.service_charge_amount).toFixed(2)}</span>
        </div>
        <div class="bill-row total-row">
          <span>Payable Amount</span>
          <span style="color: var(--primary);">${curr}${parseFloat(calculation.total_amount).toFixed(2)}</span>
        </div>

        <button class="btn btn-primary btn-block btn-lg" onclick="CustomerApp.placeOrder()" style="margin-top: 1.25rem;">
          Confirm Order • ${curr}${parseFloat(calculation.total_amount).toFixed(2)}
        </button>
      `;
    } catch (err) {
      summaryContainer.innerHTML = `<p style="color: var(--danger); font-size: 0.85rem;">${err.message}</p>`;
    }
  },

  changeCartQuantity(index, delta) {
    this.cart[index].quantity += delta;
    if (this.cart[index].quantity <= 0) {
      this.cart.splice(index, 1);
    }
    this.saveCart();
    this.renderCartBar();
    this.renderCartDrawer();
  },

  applyCoupon() {
    const input = document.getElementById("coupon-code-input");
    if (!input || !input.value.trim()) return;
    this.appliedCoupon = input.value.trim().toUpperCase();
    this.renderCartDrawer();
  },

  removeCoupon() {
    this.appliedCoupon = null;
    this.renderCartDrawer();
  },

  async placeOrder() {
    if (this.cart.length === 0) return;

    const custName = localStorage.getItem("smartdine_customer_name");
    const custPhone = localStorage.getItem("smartdine_customer_phone");
    const custEmail = localStorage.getItem("smartdine_customer_email");

    if (!custName || !custPhone) {
      this.closeCartModal();
      showToast("Please enter your name and phone number to generate your digital bill", "warning");
      this.openCustomerModal();
      return;
    }

    const payload = {
      table_token: this.token,
      customer_name: custName,
      customer_phone: custPhone,
      customer_email: custEmail || null,
      coupon_code: this.appliedCoupon,
      items: this.cart.map((c) => ({
        menu_item_id: c.menu_item_id,
        variant_id: c.variant_id,
        quantity: c.quantity,
        spice_level: c.spice_level,
        addon_ids: c.addon_ids,
        special_instructions: c.special_instructions
      }))
    };

    try {
      const order = await API.post("/api/orders", payload);
      // Clear cart
      this.cart = [];
      this.appliedCoupon = null;
      this.saveCart();
      this.closeCartModal();

      // Redirect to live order tracking
      window.location.href = `/customer/order-tracking.html?order_id=${order.id}&token=${this.token}`;
    } catch (err) {
      showToast("Order placement failed: " + err.message, "error");
    }
  },

  async requestAssistance(callType) {
    try {
      await API.post("/api/waiter/calls", {
        table_token: this.token,
        call_type: callType
      });

      let label = "Waiter called";
      if (callType === "water") label = "Water requested";
      if (callType === "cutlery") label = "Cutlery requested";
      if (callType === "bill") label = "Bill requested";

      showToast(`Request sent: ${label}. Our staff will assist you shortly!`, "success");
    } catch (err) {
      showToast("Failed to send request: " + err.message, "error");
    }
  }
};
