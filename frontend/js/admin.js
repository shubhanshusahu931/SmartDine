/**
 * SmartDine Admin Dashboard Controller & Analytics
 */

const AdminApp = {
  restaurant: null,
  analytics: null,
  revenueChart: null,
  categoryChart: null,

  async initOverview() {
    if (!Auth.requireAuth(["restaurant_admin", "super_admin"])) return;
    await this.loadAnalytics();
  },

  async loadAnalytics() {
    try {
      this.analytics = await API.get("/api/analytics");
      this.renderOverviewKPIs(this.analytics.overview);
      this.renderCharts(this.analytics);
      this.renderTopDishes(this.analytics.top_dishes);
    } catch (err) {
      console.error("Error loading analytics:", err);
      showToast("Could not load dashboard analytics: " + err.message, "error");
    }
  },

  renderOverviewKPIs(o) {
    if (!o) return;
    const revEl = document.getElementById("kpi-total-revenue");
    const todayRevEl = document.getElementById("kpi-today-revenue");
    const todayOrdersEl = document.getElementById("kpi-today-orders");
    const activeOrdersEl = document.getElementById("kpi-active-orders");
    const aovEl = document.getElementById("kpi-aov");
    const occupancyEl = document.getElementById("kpi-occupancy");

    if (revEl) revEl.textContent = `₹${parseFloat(o.total_revenue).toFixed(2)}`;
    if (todayRevEl) todayRevEl.textContent = `₹${parseFloat(o.today_revenue).toFixed(2)}`;
    if (todayOrdersEl) todayOrdersEl.textContent = o.today_orders;
    if (activeOrdersEl) activeOrdersEl.textContent = o.active_orders;
    if (aovEl) aovEl.textContent = `₹${parseFloat(o.average_order_value).toFixed(2)}`;
    if (occupancyEl) occupancyEl.textContent = `${o.table_occupancy_rate}%`;
  },

  renderCharts(data) {
    if (typeof Chart === "undefined") return;

    // 1. Revenue & Orders Trend Line Chart
    const trendCtx = document.getElementById("revenueTrendChart")?.getContext("2d");
    if (trendCtx) {
      if (this.revenueChart) this.revenueChart.destroy();
      
      const labels = data.sales_trend.map(d => d.date);
      const revenues = data.sales_trend.map(d => parseFloat(d.revenue));
      const orders = data.sales_trend.map(d => d.orders_count);

      this.revenueChart = new Chart(trendCtx, {
        type: "line",
        data: {
          labels: labels,
          datasets: [
            {
              label: "Revenue (₹)",
              data: revenues,
              borderColor: "#FF6633",
              backgroundColor: "rgba(255, 102, 51, 0.15)",
              borderWidth: 3,
              fill: true,
              tension: 0.35,
              yAxisID: "y"
            },
            {
              label: "Orders Count",
              data: orders,
              borderColor: "#3B82F6",
              backgroundColor: "transparent",
              borderWidth: 2,
              borderDash: [5, 5],
              tension: 0.35,
              yAxisID: "y1"
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { labels: { color: "#E2E8F0" } }
          },
          scales: {
            x: {
              grid: { color: "#2D3139" },
              ticks: { color: "#92949C" }
            },
            y: {
              type: "linear",
              display: true,
              position: "left",
              grid: { color: "#2D3139" },
              ticks: { color: "#92949C" }
            },
            y1: {
              type: "linear",
              display: true,
              position: "right",
              grid: { drawOnChartArea: false },
              ticks: { color: "#92949C" }
            }
          }
        }
      });
    }

    // 2. Category Sales Doughnut Chart
    const catCtx = document.getElementById("categoryBreakdownChart")?.getContext("2d");
    if (catCtx) {
      if (this.categoryChart) this.categoryChart.destroy();

      const catLabels = data.category_breakdown.map(c => c.category_name);
      const catSales = data.category_breakdown.map(c => parseFloat(c.total_sales));

      this.categoryChart = new Chart(catCtx, {
        type: "doughnut",
        data: {
          labels: catLabels,
          datasets: [
            {
              data: catSales,
              backgroundColor: [
                "#FF6633",
                "#3B82F6",
                "#22C55E",
                "#F59E0B",
                "#A855F7",
                "#EC4899"
              ],
              borderColor: "#1B1D22",
              borderWidth: 2
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom", labels: { color: "#E2E8F0", boxWidth: 12 } }
          }
        }
      });
    }
  },

  renderTopDishes(dishes) {
    const container = document.getElementById("top-dishes-table");
    if (!container) return;

    if (!dishes || dishes.length === 0) {
      container.innerHTML = `<tr><td colspan="3" style="text-align: center; color: var(--text-muted);">No sales data recorded yet.</td></tr>`;
      return;
    }

    container.innerHTML = dishes.map((d, idx) => `
      <tr>
        <td><b>#${idx + 1}</b> ${d.item_name}</td>
        <td>${d.total_quantity} sold</td>
        <td style="font-weight: 700; color: var(--primary);">₹${parseFloat(d.total_sales).toFixed(2)}</td>
      </tr>
    `).join('');
  }
};
