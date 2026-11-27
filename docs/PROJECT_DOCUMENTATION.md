# SmartDine – Complete System Architecture & Operational Documentation

SmartDine is an end-to-end, production-style restaurant management and QR-based digital dining web application. Built for high-volume hospitality operations, it unifies customer ordering, kitchen execution, floor service, stock inventory, and executive business analytics into a single reactive platform.

---

## 1. System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        SmartDine Unified Architecture                  │
└────────────────────────────────────────────────────────────────────────┘

  [Customer Smartphone]      [Kitchen Tablet (KDS)]     [Waiter Smartphone]
         │                            │                         │
         │ (QR Scan / WebSocket)       │ (Live Ticket Queue)     │ (Floor Plan)
         ▼                            ▼                         ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │                  FastAPI Application Server                     │
   │  ┌───────────────────────┐         ┌──────────────────────────┐ │
   │  │   Static Web Server   │         │    WebSocket Manager     │ │
   │  │  (HTML5/CSS3/Vanilla) │         │ (Role & Room Isolation)  │ │
   │  └───────────────────────┘         └──────────────────────────┘ │
   │  ┌────────────────────────────────────────────────────────────┐ │
   │  │                       API Routers                          │ │
   │  │  /auth /qr /tables /menu /orders /kitchen /waiter /billing │ │
   │  └────────────────────────────────────────────────────────────┘ │
   │  ┌────────────────────────────────────────────────────────────┐ │
   │  │                     Service Layer                          │ │
   │  │  QR Engine • ReportLab PDF • Inventory Deductor • Security │ │
   │  └────────────────────────────────────────────────────────────┘ │
   └────────────────────────────────┬────────────────────────────────┘
                                    │
                                    ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │                  Database (MySQL 8.0+ / SQLite)                 │
   │  21 Normalized Tables • Foreign Keys • Decimal Money Snapshots  │
   └─────────────────────────────────────────────────────────────────┘
```

---

## 2. End-to-End Operational Lifecycle

SmartDine connects all dining personas through an uninterrupted feedback loop:

1. **Table Provisioning & QR Setup (Admin):**
   - The restaurant manager creates dining tables in the Admin Dashboard (`/admin/tables.html`).
   - The system generates a cryptographic 24-byte URL-safe token and creates a stylized branded QR code image via `qrcode` and `Pillow`.
   - The QR code is printed or displayed directly on table tents.

2. **Touchless Menu Browsing & Customization (Customer):**
   - The customer scans the table QR code on their smartphone camera.
   - The phone opens the URL `/menu/{token}`, redirecting to the mobile-first customer interface (`/customer/menu.html?token=...`).
   - The backend validates the cryptographic token, binding the diner to their restaurant table automatically.
   - The customer explores dishes by category, dietary preference (Veg / Non-Veg / Bestseller), and search.
   - Tapping **ADD +** opens the customization drawer:
     - Portion sizes (e.g. Regular, Double Patty).
     - Spice level selector (Mild, Medium, Hot, Inferno).
     - Extra add-ons and toppings with dynamic price recalculation.
     - Cooking instructions (e.g. "Less oil", "No onions").

3. **Cart Verification & Order Placement:**
   - The customer reviews items in the bottom cart drawer.
   - Real-time cart calculation calls `/api/orders/calculate`, validating catalog prices, checking coupon eligibility (e.g. `WELCOME20`), calculating GST (5%), and calculating restaurant service charges (2.5%).
   - The customer confirms the order. Duplicate submissions within 5 seconds are blocked with a `409 Conflict`.
   - The order is saved to MySQL, and the active `table_session` is initialized.

4. **Instant Kitchen Notification & Dispatch (KDS):**
   - The Kitchen Display System (`/kitchen/index.html`) instantly receives the `new_order` event via WebSockets and plays an audio chime using the Web Audio API synthesizer.
   - The chef reviews the item breakdown, spice levels, and notes on high-contrast cards.
   - The chef accepts the order with an estimated preparation timer (e.g., 20 mins).
   - Once preparation begins, the chef clicks **Start Cooking 🔥**. The system automatically queries linked recipes and deducts raw inventory ingredients.
   - When all items are cooked, clicking **Mark Ready 🔔** notifies the floor staff.

5. **Floor Service & Table Management (Waiter):**
   - The waiter dashboard (`/waiter/index.html`) visually shows table statuses on an interactive restaurant floor plan:
     - 🟢 **Available:** Table empty and clean.
     - 🔵 **Ordering:** Guests browsing or order submitted.
     - 🟠 **Preparing:** Food cooking on the line.
     - 🟣 **Ready:** Food ready for pickup.
     - 🔴 **Needs Assistance:** Guest called waiter / requested water / cutlery / bill.
   - A chime alerts waiters to ready food. The waiter delivers the order and clicks **Serve Food ✓**.

6. **Bill Settlement & Invoice Generation:**
   - Diners can view their running bill at any time (`/customer/bill.html?token=...`).
   - Features included:
     - Itemized receipt breakdown.
     - Add staff tip / gratuity (5%, 10%, 15%, or custom).
     - Split bill calculator (calculates exact per-person share).
     - Payment methods: Cash at Table, Instant UPI, Card Terminal, or Simulated Online Payment.
     - One-click official PDF invoice download generated dynamically using ReportLab.
   - After payment confirmation, the waiter marks the table clean & available (`/api/waiter/tables/{id}/reset`), closing the table session.

---

## 3. Security & Validation Safeguards

- **No Public Secret Leakage:** No database credentials or secret keys are stored in client-side code.
- **Cryptographic Table Identity:** QR codes contain unpredictable random tokens (`secrets.token_urlsafe(24)`), preventing diners from snooping on adjacent tables.
- **Strict Server-Side Price Verification:** All line item totals, taxes, and discounts are computed on the backend during order creation and checkout. Client-side price tampering is impossible.
- **Password Protection:** User passwords hashed using industry-standard bcrypt with unique salts.
- **Role-Based Access Control (RBAC):** Every endpoint enforces strict role validation (`require_admin`, `require_kitchen`, `require_waiter`). Unauthorized requests return `403 Forbidden`.
- **SQL Injection Prevention:** 100% of database interactions run through SQLAlchemy 2.0 ORM with parameterized queries.

---

## 4. UI/UX Design System

SmartDine is crafted with a high-contrast dark palette tailored for restaurant screens:
- **Background (`--bg-main`):** `#101114` (Deep Charcoal)
- **Surfaces (`--bg-surface`):** `#1B1D22` (Card surface)
- **Elevated (`--bg-surface-elevated`):** `#24272E`
- **Primary Accent (`--primary`):** `#FF6633` (Vibrant Warm Flame Orange)
- **Secondary (`--text-main`):** `#F5F5F5` (High-contrast Off-White)
- **Muted (`--text-muted`):** `#92949C` (Readable Gray)
- **Success (`--success`):** `#22C55E` (Green status)
- **Danger (`--danger`):** `#EF4444` (Alert red)

