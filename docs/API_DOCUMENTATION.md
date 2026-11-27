# SmartDine – Complete REST & WebSocket API Documentation

SmartDine delivers an OpenAPI 3.0 compliant API built with **FastAPI**. Live interactive documentation is accessible at `/api/docs` (Swagger UI) and `/api/redoc` (ReDoc).

---

## 1. Authentication & Security Model

SmartDine employs standard OAuth2 Bearer token authentication via JSON Web Tokens (JWT) signed with HMAC-SHA256 (`HS256`).

### Header Format
```http
Authorization: Bearer <access_token>
```

### User Roles
- `super_admin`: Global platform administrator
- `restaurant_admin`: Restaurant manager / owner
- `kitchen_staff`: Chefs and kitchen display system operators
- `waiter`: Floor staff and service managers
- `guest` (Customer): Anonymous QR-authenticated dining patron

---

## 2. API Endpoints Reference

### 2.1 Authentication (`/api/auth`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/auth/login` | Public | Authenticates user; returns JWT token, role, and restaurant ID |
| `GET` | `/api/auth/me` | Authenticated | Retrieves current authenticated user profile |
| `POST` | `/api/auth/users` | Admin | Registers a new staff member (waiter, kitchen, or admin) |
| `GET` | `/api/auth/users` | Admin | Lists all staff accounts in the restaurant |
| `PUT` | `/api/auth/users/{user_id}` | Admin | Modifies staff role, contact info, or active status |

---

### 2.2 QR Codes & Table Validation (`/api/qr`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/qr/validate/{token}` | Public (Customer) | Validates QR token; returns restaurant details, table metadata, and settings |
| `GET` | `/api/qr/table/{table_id}` | Admin / Waiter | Generates and returns a downloadable branded QR code image |
| `GET` | `/menu/{token}` | Public (Browser) | Redirects patron scanning a physical QR code to `/customer/menu.html?token={token}` |

---

### 2.3 Table Management (`/api/tables`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/tables` | Admin / Waiter | Retrieves list of all restaurant tables |
| `POST` | `/api/tables` | Admin | Creates a new table, issues cryptographic token, and renders QR PNG |
| `PUT` | `/api/tables/{table_id}` | Admin | Updates table number, capacity, or section |
| `POST` | `/api/tables/{table_id}/regenerate-qr` | Admin | Revokes previous QR token and issues a new QR code |
| `DELETE` | `/api/tables/{table_id}` | Admin | Deactivates/removes a dining table |

---

### 2.4 Digital Menu & Categories (`/api/categories`, `/api/menu`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/categories` | Public | Lists active menu categories with display ordering |
| `POST` | `/api/categories` | Admin | Creates a new category |
| `DELETE` | `/api/categories/{id}` | Admin | Removes category |
| `GET` | `/api/menu` | Public | Retrieves full catalog of dishes, variants, and add-ons |
| `GET` | `/api/menu/{id}` | Public | Retrieves specific dish with ingredients and customization rules |
| `POST` | `/api/menu` | Admin | Creates a new food item |
| `PUT` | `/api/menu/{id}` | Admin | Modifies dish details or toggles real-time availability |
| `POST` | `/api/menu/upload-image` | Admin | Uploads food dish photography |
| `DELETE` | `/api/menu/{id}` | Admin | Removes food item |

---

### 2.5 Orders & Cart Engine (`/api/orders`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/orders/calculate` | Public (QR Token) | Server-side cart verification; computes subtotal, coupon savings, GST, and service charge |
| `POST` | `/api/orders` | Public (QR Token) | Places a new order; generates order number; prevents duplicate submissions |
| `GET` | `/api/orders/{id}` | Authenticated / QR | Retrieves live order status, checklist, and timestamps |
| `GET` | `/api/orders` | Admin / Staff | Queries orders filtered by status, payment, table, or date |
| `PUT` | `/api/orders/{id}/status` | Admin / Staff | Updates status (e.g. cancelled with reason) |
| `PUT` | `/api/orders/{id}/items/{item_id}/status` | Kitchen | Toggles preparation status of individual ticket item |

---

### 2.6 Kitchen Display System (`/api/kitchen`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/kitchen/orders` | Kitchen / Admin | Real-time queue of pending, accepted, preparing, and ready tickets |
| `POST` | `/api/kitchen/orders/{id}/accept` | Kitchen / Admin | Accepts ticket and sets estimated prep time |
| `POST` | `/api/kitchen/orders/{id}/start-preparing` | Kitchen / Admin | Sets status to preparing; automatically triggers raw inventory deduction |
| `POST` | `/api/kitchen/orders/{id}/ready` | Kitchen / Admin | Marks order as ready; notifies floor staff via WebSockets |
| `POST` | `/api/kitchen/orders/{id}/reject` | Kitchen / Admin | Rejects order with documented reason |

---

### 2.7 Waiter & Floor Plan (`/api/waiter`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/waiter/tables` | Waiter / Admin | Real-time floor plan overview with occupancy, orders, and alarm badges |
| `GET` | `/api/waiter/calls` | Waiter / Admin | Active customer assistance calls (water, waiter, cutlery, bill) |
| `POST` | `/api/waiter/calls` | Public (QR Token) | Dispatches assistance call from customer table |
| `PUT` | `/api/waiter/calls/{id}/acknowledge` | Waiter / Admin | Acknowledges pending assistance request |
| `PUT` | `/api/waiter/calls/{id}/complete` | Waiter / Admin | Resolves assistance ticket |
| `POST` | `/api/waiter/orders/{id}/serve` | Waiter / Admin | Confirms food delivered to table |
| `POST` | `/api/waiter/tables/{id}/reset` | Waiter / Admin | Resets table to clean & available, closing active table session |

---

### 2.8 Billing, Payments & PDF Invoices (`/api/billing`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/billing/table/{token}/bill` | Public (QR Token) | Current aggregated bill for table session with itemized lines |
| `POST` | `/api/billing/split` | Public | Calculates per-person equal or custom bill splits |
| `POST` | `/api/billing/pay` | Public / Staff | Processes payment (Cash, Card, UPI, Online Simulated) |
| `GET` | `/api/billing/orders/{id}/invoice-pdf` | Public / Staff | Generates downloadable ReportLab PDF invoice |
| `GET` | `/api/billing/table/{token}/invoice-pdf` | Public (QR Token) | Downloads consolidated session PDF invoice |

---

### 2.9 Inventory Management (`/api/inventory`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/inventory` | Kitchen / Admin | Raw stock ledger with low-stock warnings |
| `POST` | `/api/inventory` | Admin | Registers new raw ingredient |
| `POST` | `/api/inventory/{id}/adjust` | Kitchen / Admin | Adjusts stock level with transaction logging; prevents negative stock |
| `GET` | `/api/inventory/transactions/{id}`| Kitchen / Admin | Audit trail of restocks, wastage, and order consumption |
| `GET` | `/api/inventory/recipes/{dish_id}`| Kitchen / Admin | Ingredient formula required per dish |
| `POST` | `/api/inventory/recipes` | Admin | Links raw materials and portion quantities to menu dishes |

---

### 2.10 Executive Analytics (`/api/analytics`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/analytics` | Admin | Comprehensive metrics: revenue, 7-day trend, peak ordering hours, popular dishes, category breakdown, payment methods |

---

## 3. Real-Time WebSockets Engine (`/ws/restaurant/{restaurant_id}`)

### Connection URL
```
ws://<host>:<port>/ws/restaurant/{restaurant_id}?role={role}&order_id={id}&table_id={id}
```

### Core Broadcast Events
| Event Name | Dispatched To | Trigger Event |
|---|---|---|
| `new_order` | Kitchen, Waiters, Admins | Customer confirms cart order |
| `order_accepted` | Customer Table, Admins | Kitchen accepts ticket with prep time |
| `order_preparing` | Customer Table, Floor Staff | Cooking starts; raw inventory deducted |
| `order_ready` | Customer Table, Waiters | Kitchen finishes dish; chime plays on waiter device |
| `order_served` | Customer Table, Kitchen | Waiter delivers food to table |
| `order_cancelled` | Kitchen, Customer Table | Staff or admin cancels order |
| `waiter_called` | Waiters, Admins | Customer calls waiter / requests water / cutlery |
| `bill_requested` | Waiters, Admins | Customer requests bill at table |
| `payment_completed`| Waiters, Admins, Table | Transaction settled; table session updated |

