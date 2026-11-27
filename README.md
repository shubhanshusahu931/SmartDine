# SmartDine – Complete QR-Based Restaurant Ordering & Management System

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-green.svg)](https://fastapi.tiangolo.com/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0%2B-red.svg)](https://www.sqlalchemy.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0%2B-orange.svg)](https://www.mysql.com/)
[![WebSockets](https://img.shields.io/badge/WebSockets-Real--Time-yellow.svg)](https://websockets.readthedocs.io/)
[![License](https://img.shields.io/badge/License-MIT-purple.svg)]()

**SmartDine** is a full-stack, production-grade restaurant operating system and digital dining application. Customers scan a cryptographic QR code at their table to browse digital menus, customize food, place orders, track kitchen cooking live, call for service, and settle bills. Kitchen chefs, floor waiters, and restaurant managers operate dedicated role-based dashboards synchronized via real-time WebSockets.

---

## 🌟 Key Features

- **📱 Customer Mobile-First QR Ordering:**
  - Cryptographically secure table token verification (`/menu/{token}`).
  - Search, category filter, dietary toggles (Veg / Non-Veg / Bestsellers).
  - Food customization: portion sizes, spice levels (Mild to Inferno), optional toppings/add-ons, and special cooking instructions.
  - Cart engine with server-side price validation, promotional coupons (`WELCOME20`), GST (5%), and service charge calculations.
  - Real-time order progress tracking with animated stepper and live preparation countdown timer.
  - In-app assistance alarms: Call Waiter, Water, Cutlery, and Bill Request.
  - Bill settlement: tip selection (5%, 10%, 15%), split bill calculator, cash/card/UPI/online simulation, and instant PDF invoice download.
  - Food quality and service ratings with customer feedback.

- **🍳 Kitchen Display System (KDS):**
  - Live incoming ticket board updated via WebSockets without page refreshes.
  - Web Audio API synthesizer for alert chimes on new orders.
  - Ticket timers with urgency color coding (>20m).
  - Item-by-item preparation checklists.
  - One-click workflow: Accept with prep time, Start Cooking, and Mark Ready for Pickup.
  - Automatic raw inventory stock deduction linked to culinary recipe formulations.

- **🛎️ Waiter Floor Plan & Service Hub:**
  - Interactive restaurant map displaying real-time table statuses:
    `Available`, `Occupied`, `Ordering`, `Preparing`, `Ready`, and `Needs Assistance`.
  - Flashing visual alarms for table assistance requests.
  - One-click food served confirmation and table sanitization/reset.

- **📊 Restaurant Admin & Business Analytics:**
  - Executive KPI summary: Total revenue, today's sales, active orders, and table occupancy rate.
  - Interactive Chart.js visualizations: 7-day revenue trend, peak ordering hours (24h timeline), menu category breakdown, and payment methods.
  - Table management: create tables, configure seating, generate branded QR code images, and regenerate revoked tokens.
  - Digital menu management: categories, dishes, variants, add-ons, availability toggles, and photo uploads.
  - Staff management: role-based access assignment (`restaurant_admin`, `kitchen_staff`, `waiter`).
  - Raw inventory ledger: ingredient tracking, unit costs, min-stock warning thresholds, and adjustment audit logs.
  - Official tax invoice generation via ReportLab.

---

## 🏗️ Architecture & Technology Stack

```
SmartDine/
│
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI server & static file mounts
│   │   ├── config.py                # Environment configuration
│   │   ├── database.py              # SQLAlchemy engine (MySQL 8 / SQLite)
│   │   ├── models/                  # 21 Normalized database entities
│   │   ├── schemas/                 # Pydantic V2 validation models
│   │   ├── routers/                 # Modular API controllers
│   │   ├── services/                # QR, Invoice PDF, Inventory, Analytics
│   │   ├── websocket/               # Real-time WebSocket connection manager
│   │   ├── utils/                   # Security, password hashing & JWT
│   │   └── dependencies/            # Role-based route guards
│   ├── generated_qr/                # Stylized QR PNG image output
│   ├── uploads/                     # Uploaded food item media
│   ├── tests/                       # Pytest automated test suite
│   ├── seed.py                      # Production sample data seeder
│   ├── requirements.txt             # Python dependencies
│   └── .env.example                 # Environment configuration template
│
├── frontend/
│   ├── index.html                   # Platform hub & role portal switcher
│   ├── customer/                    # Mobile-first customer menu, tracker & bill
│   ├── admin/                       # Administration panels & analytics
│   ├── kitchen/                     # Kitchen Display System (KDS)
│   ├── waiter/                      # Waiter interactive floor plan
│   ├── auth/                        # Staff & manager login portal
│   ├── css/                         # Premium dark charcoal theme stylesheets
│   └── js/                          # Vanilla JS controllers & WebSocket client
│
├── docs/
│   ├── PROJECT_DOCUMENTATION.md     # System design & lifecycle guide
│   ├── API_DOCUMENTATION.md         # Complete REST & WebSocket API specs
│   ├── DATABASE_SCHEMA.md           # ERD & 21-table data dictionary
│   └── smartdine.sql                # Production MySQL 8 schema script
│
├── pytest.ini                       # Automated test configuration
├── .gitignore
└── README.md
```

- **Backend:** Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2.0 ORM, MySQL 8.0+ (with automatic SQLite fallback for testing), Pydantic V2, PyJWT, passlib/bcrypt, WebSockets, qrcode, Pillow, ReportLab.
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES6+), Fetch API, Chart.js, Web Audio API synthesizer.

---

## 🚀 Quick Start & Installation (Windows / Linux / macOS)

### 1. Clone & Enter Project Directory
```powershell
cd "c:\Users\shubh\OneDrive\Desktop\restaurent project"
```

### 2. Configure Environment Variables
Copy `.env.example` to `backend/.env`:
```powershell
copy backend\.env.example backend\.env
```

To use **MySQL 8.0+**, set your connection string in `backend/.env`:
```ini
DATABASE_URL="mysql+pymysql://root:yourpassword@localhost:3306/smartdine"
```
*(If MySQL is not running locally, SmartDine automatically falls back to SQLite `smartdine.db` for development and testing without interruptions!)*

### 3. Create Python Virtual Environment & Install Dependencies
```powershell
# Create virtual environment
python -m venv backend\venv

# Activate virtual environment
backend\venv\Scripts\activate

# Install requirements
pip install -r backend\requirements.txt
```

### 4. Seed the Database
Initialize the 21 normalized tables and load sample restaurant profile, tables, categories, menu items, inventory, coupons, and staff accounts:
```powershell
python backend\seed.py
```

### 5. Launch the Application Server
```powershell
uvicorn app.main:app --app-dir backend --reload --port 8000
```

The application serves both backend APIs and the frontend from a single server:
- **Platform Portal:** [http://localhost:8000/](http://localhost:8000/)
- **Customer Menu (Sample Table 1):** [http://localhost:8000/customer/menu.html?token=2Eyai5J9OGu7Hcr8wCLz6gurdlCBkXme](http://localhost:8000/customer/menu.html?token=2Eyai5J9OGu7Hcr8wCLz6gurdlCBkXme)
- **Kitchen Display System (KDS):** [http://localhost:8000/kitchen/index.html](http://localhost:8000/kitchen/index.html)
- **Waiter Floor Plan:** [http://localhost:8000/waiter/index.html](http://localhost:8000/waiter/index.html)
- **Admin Dashboard:** [http://localhost:8000/admin/index.html](http://localhost:8000/admin/index.html)
- **Interactive OpenAPI Docs:** [http://localhost:8000/api/docs](http://localhost:8000/api/docs)

---

## 👥 Default Demo Credentials

| Role | Email | Password | Access Area |
|---|---|---|---|
| **Restaurant Admin** | `manager@charcoal.com` | `Manager@1234` | Full Admin Dashboard & Analytics |
| **Kitchen Staff** | `chef@charcoal.com` | `Chef@1234` | Kitchen Display System (KDS) |
| **Floor Waiter** | `waiter@charcoal.com` | `Waiter@1234` | Interactive Floor Plan & Service Hub |
| **Super Admin** | `admin@smartdine.io` | `Admin@1234` | Platform Master Administration |
| **Customer** | *No login needed* | *Scan QR Token* | Mobile-first Digital Menu & Cart |

---

## 🧪 Running Automated Tests

Run the test suite using pytest:
```powershell
python -m pytest backend/tests
```

**Coverage includes:**
- User registration, authentication & password verification.
- Role-based access control (RBAC) and data isolation.
- Table QR token validation & secure redirect.
- Menu CRUD, variants, and add-on association.
- Server-side cart bill calculation & coupon validation.
- Order creation & 5-second duplicate submission rejection.
- Kitchen order lifecycle (`pending` -> `accepted` -> `preparing` -> `ready` -> `served`).
- Waiter calls, acknowledgment, and table cleanup/reset.
- ReportLab PDF tax invoice generation.
- Raw inventory management & automatic stock deduction upon cooking.

---

## 📄 License
This project is licensed under the MIT License.

python -m uvicorn app.main:app --reload --port 8000