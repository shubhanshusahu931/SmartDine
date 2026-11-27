# SmartDine – Database Architecture & Schema Specification

This document details the normalized relational database architecture for **SmartDine**, built for MySQL 8.0+ and SQLAlchemy ORM.

---

## 1. Architectural Overview & Design Principles

- **Engine:** MySQL 8.0+ (InnoDB) / SQLite 3 compatible for zero-dependency local testing.
- **Character Set:** `utf8mb4` with collation `utf8mb4_unicode_ci` for full multi-lingual and emoji compatibility.
- **Monetary Precision:** Stored strictly using `DECIMAL(10, 2)` or `DECIMAL(12, 2)` to eliminate floating-point rounding errors.
- **Historical Immutability:** Order line items store historical price snapshots (`unit_price`, `subtotal`, `tax_amount`, `discount_amount`) rather than referencing mutable menu tables, ensuring invoices remain tamper-proof.
- **Tenant Isolation:** Multi-tenant architecture keyed on `restaurant_id` across tables, guaranteeing strict data isolation.
- **Secure Identifiers:** URL-safe cryptographic tokens (`token_urlsafe(24)`) used for table QR codes preventing ID-enumeration attacks.

---

## 2. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    RESTAURANTS ||--|| RESTAURANT_SETTINGS : configures
    RESTAURANTS ||--o{ USERS : employs
    RESTAURANTS ||--o{ RESTAURANT_TABLES : operates
    RESTAURANTS ||--o{ MENU_CATEGORIES : organizes
    RESTAURANTS ||--o{ MENU_ITEMS : serves
    RESTAURANTS ||--o{ FOOD_ADDONS : stocks
    RESTAURANTS ||--o{ ORDERS : processes
    RESTAURANTS ||--o{ PAYMENTS : records
    RESTAURANTS ||--o{ INVENTORY_ITEMS : tracks
    RESTAURANTS ||--o{ COUPONS : issues

    RESTAURANT_TABLES ||--o{ TABLE_SESSIONS : hosts
    RESTAURANT_TABLES ||--o{ ORDERS : places
    RESTAURANT_TABLES ||--o{ WAITER_CALLS : generates

    MENU_CATEGORIES ||--o{ MENU_ITEMS : categorizes
    MENU_ITEMS ||--o{ FOOD_VARIANTS : provides
    MENU_ITEMS ||--o{ MENU_ITEM_ADDONS : associates
    FOOD_ADDONS ||--o{ MENU_ITEM_ADDONS : linked_via
    MENU_ITEMS ||--o{ RECIPES : requires
    INVENTORY_ITEMS ||--o{ RECIPES : consumed_by
    INVENTORY_ITEMS ||--o{ INVENTORY_TRANSACTIONS : logs

    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ ORDER_STATUS_HISTORY : audits
    ORDERS ||--o{ PAYMENTS : settles
    ORDER_ITEMS ||--o{ ORDER_ITEM_ADDONS : includes
```

---

## 3. Table Dictionary & Field Specifications

### 3.1 `restaurants`
Represents restaurant establishments managed on the platform.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Unique restaurant primary key |
| `name` | VARCHAR(150) | NOT NULL | Official dining establishment name |
| `slug` | VARCHAR(150) | UNIQUE, NOT NULL | URL-friendly identifier |
| `description` | TEXT | NULL | Cuisine profile and brand summary |
| `phone` | VARCHAR(30) | NULL | Primary contact phone |
| `email` | VARCHAR(100) | NULL | Business email address |
| `address` | TEXT | NULL | Full physical address |
| `logo_url` | VARCHAR(255) | NULL | Restaurant logo or avatar path |
| `currency` | VARCHAR(10) | DEFAULT 'INR' | ISO 4217 Currency Code |
| `currency_symbol` | VARCHAR(10) | DEFAULT '₹' | Display currency symbol |
| `is_active` | BOOLEAN | DEFAULT TRUE | Operational status flag |
| `created_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | Record creation timestamp |
| `updated_at` | DATETIME | ON UPDATE CURRENT_TIMESTAMP | Last modification timestamp |

### 3.2 `restaurant_settings`
Configuration parameters for billing, opening hours, and automated inventory.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Settings primary key |
| `restaurant_id` | INT | FK -> `restaurants.id`, UNIQUE | 1:1 restaurant relation |
| `gst_percentage` | DECIMAL(5,2) | DEFAULT 5.00 | Goods & Services Tax percentage |
| `service_charge_percentage` | DECIMAL(5,2) | DEFAULT 2.50 | Optional service charge rate |
| `enable_coupons` | BOOLEAN | DEFAULT TRUE | Toggle customer promotional coupons |
| `allow_table_ordering` | BOOLEAN | DEFAULT TRUE | Toggle direct QR order placement |
| `opening_time` | VARCHAR(10) | DEFAULT '09:00 AM' | Daily opening schedule |
| `closing_time` | VARCHAR(10) | DEFAULT '11:00 PM' | Daily closing schedule |
| `auto_deduct_inventory` | BOOLEAN | DEFAULT TRUE | Automatic stock deduction on order prep |
| `currency_symbol` | VARCHAR(10) | DEFAULT '₹' | Visual currency sign |

### 3.3 `users`
Staff and administrator accounts with role-based credentials.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | User primary key |
| `restaurant_id` | INT | FK -> `restaurants.id`, NULLABLE | Associated restaurant (Super admin is NULL) |
| `full_name` | VARCHAR(120) | NOT NULL | Employee or manager name |
| `email` | VARCHAR(120) | UNIQUE, NOT NULL | Login credential |
| `hashed_password` | VARCHAR(255) | NOT NULL | Bcrypt hashed password |
| `role` | VARCHAR(30) | NOT NULL | `super_admin`, `restaurant_admin`, `waiter`, `kitchen_staff` |
| `phone` | VARCHAR(30) | NULL | Employee contact |
| `is_active` | BOOLEAN | DEFAULT TRUE | Active account flag |

### 3.4 `restaurant_tables`
Physical dining tables equipped with secure QR codes.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Table primary key |
| `restaurant_id` | INT | FK -> `restaurants.id` | Dining branch |
| `table_number` | VARCHAR(50) | NOT NULL | Table label (e.g., "Table 1", "Rooftop-4") |
| `capacity` | INT | DEFAULT 4 | Seating count |
| `floor` | VARCHAR(100) | DEFAULT 'Main Dining Area' | Section / floor zone |
| `qr_code_token` | VARCHAR(100) | UNIQUE, NOT NULL | Cryptographic URL-safe token |
| `qr_image_path` | VARCHAR(255) | NULL | Relative path to rendered QR PNG |
| `status` | VARCHAR(30) | DEFAULT 'available' | `available`, `occupied`, `ordering`, `preparing`, `ready`, `needs_assistance` |
| `is_active` | BOOLEAN | DEFAULT TRUE | Table operational flag |

### 3.5 `table_sessions`
Active dining sessions tracking guest turnover and total bill aggregation.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Session primary key |
| `restaurant_id` | INT | FK -> `restaurants.id` | Restaurant reference |
| `table_id` | INT | FK -> `restaurant_tables.id` | Table reference |
| `session_token` | VARCHAR(100) | UNIQUE, NOT NULL | Session tracking token |
| `status` | VARCHAR(20) | DEFAULT 'active' | `active` or `closed` |
| `started_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | Session start time |
| `closed_at` | DATETIME | NULL | Session closure time |
| `total_amount` | DECIMAL(10,2) | DEFAULT 0.00 | Total bill accumulated |
| `paid_amount` | DECIMAL(10,2) | DEFAULT 0.00 | Amount paid to date |

### 3.6 `menu_categories`
Classification for digital menu presentation.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Category primary key |
| `restaurant_id` | INT | FK -> `restaurants.id` | Restaurant reference |
| `name` | VARCHAR(100) | NOT NULL | Category title (e.g. "Woodfired Pizzas") |
| `description` | TEXT | NULL | Category overview |
| `icon_name` | VARCHAR(50) | DEFAULT 'utensils' | Category badge icon |
| `display_order` | INT | DEFAULT 0 | Menu sort order |
| `is_active` | BOOLEAN | DEFAULT TRUE | Visibility flag |

### 3.7 `menu_items`
Dishes and beverages available on the menu.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Item primary key |
| `restaurant_id` | INT | FK -> `restaurants.id` | Restaurant reference |
| `category_id` | INT | FK -> `menu_categories.id` | Category reference |
| `name` | VARCHAR(150) | NOT NULL | Food item name |
| `description` | TEXT | NULL | Ingredients and flavor notes |
| `base_price` | DECIMAL(10,2) | NOT NULL | Base catalog price |
| `is_veg` | BOOLEAN | DEFAULT TRUE | Vegetarian dietary flag |
| `is_available` | BOOLEAN | DEFAULT TRUE | Real-time stock availability |
| `is_bestseller` | BOOLEAN | DEFAULT FALSE | Signature badge flag |
| `image_url` | VARCHAR(255) | NULL | Dish photography URL |
| `preparation_time_minutes` | INT | DEFAULT 15 | Average kitchen prep duration |

### 3.8 `food_variants`
Portion sizes and choices (e.g., Regular, Large, 500ml).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Variant primary key |
| `menu_item_id` | INT | FK -> `menu_items.id` | Associated dish |
| `name` | VARCHAR(50) | NOT NULL | Variant label (e.g. "Double Patty") |
| `price_adjustment` | DECIMAL(10,2) | DEFAULT 0.00 | Added/subtracted delta amount |
| `is_default` | BOOLEAN | DEFAULT FALSE | Default selection flag |

### 3.9 `food_addons` & `menu_item_addons`
Optional customizations, dips, sides, and toppings.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Addon primary key |
| `restaurant_id` | INT | FK -> `restaurants.id` | Restaurant reference |
| `name` | VARCHAR(100) | NOT NULL | Add-on name (e.g. "Extra Truffle Oil") |
| `price` | DECIMAL(10,2) | DEFAULT 0.00 | Additional cost |
| `is_available` | BOOLEAN | DEFAULT TRUE | Addon availability |

### 3.10 `orders` & `order_items`
Order header and itemized lines with historical price freezing.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INT | PK, Auto Increment | Order primary key |
| `order_number` | VARCHAR(50) | UNIQUE, NOT NULL | Unique customer-facing reference (e.g. "ORD-20261118-4912") |
| `restaurant_id` | INT | FK -> `restaurants.id` | Restaurant reference |
| `table_id` | INT | FK -> `restaurant_tables.id`, NULL | Table placed from |
| `session_id` | INT | FK -> `table_sessions.id`, NULL | Active dining session |
| `customer_name` | VARCHAR(100) | DEFAULT 'Guest Customer' | Diner identifier |
| `status` | VARCHAR(30) | DEFAULT 'pending' | `pending`, `accepted`, `preparing`, `ready`, `served`, `completed`, `cancelled` |
| `subtotal` | DECIMAL(10,2) | NOT NULL | Itemized lines subtotal |
| `discount_amount` | DECIMAL(10,2) | DEFAULT 0.00 | Deducted promotional savings |
| `tax_amount` | DECIMAL(10,2) | DEFAULT 0.00 | Calculated GST |
| `service_charge` | DECIMAL(10,2) | DEFAULT 0.00 | Calculated service fee |
| `tip_amount` | DECIMAL(10,2) | DEFAULT 0.00 | Optional staff gratuity |
| `total_amount` | DECIMAL(10,2) | NOT NULL | Final payable sum |
| `payment_status` | VARCHAR(20) | DEFAULT 'unpaid' | `unpaid`, `paid`, `refunded` |

### 3.11 `order_status_history`
Complete audit trail of lifecycle progression with timestamped staff attribution.

### 3.12 `payments`
Settled transactions supporting Cash, Card, UPI, and Simulated Gateway.

### 3.13 `waiter_calls`
Live assistance dispatch tickets (Water, Cutlery, Waiter, Bill).

### 3.14 `inventory_items`, `recipes`, `inventory_transactions`
Raw material stock control with automatic consumption deduction upon order cooking.

---

## 4. Database Setup & Initialization

Execute the SQL script directly on MySQL 8+:

```bash
mysql -u root -p < docs/smartdine.sql
```

Or run the Python seed engine:

```bash
python backend/seed.py
```

