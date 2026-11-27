-- ============================================================================
-- SmartDine Database Schema (MySQL 8.0+)
-- Complete Production Schema for QR-Based Restaurant Ordering & Management
-- ============================================================================

CREATE DATABASE IF NOT EXISTS `smartdine` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `smartdine`;

SET FOREIGN_KEY_CHECKS = 0;

-- 1. Restaurants
DROP TABLE IF EXISTS `restaurants`;
CREATE TABLE `restaurants` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(150) NOT NULL,
    `slug` VARCHAR(150) NOT NULL UNIQUE,
    `description` TEXT NULL,
    `phone` VARCHAR(30) NULL,
    `email` VARCHAR(100) NULL,
    `address` TEXT NULL,
    `logo_url` VARCHAR(255) NULL,
    `currency` VARCHAR(10) DEFAULT 'INR',
    `currency_symbol` VARCHAR(10) DEFAULT '₹',
    `is_active` BOOLEAN DEFAULT TRUE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_rest_slug` (`slug`),
    INDEX `idx_rest_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Restaurant Settings
DROP TABLE IF EXISTS `restaurant_settings`;
CREATE TABLE `restaurant_settings` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL UNIQUE,
    `gst_percentage` DECIMAL(5,2) DEFAULT 5.00,
    `service_charge_percentage` DECIMAL(5,2) DEFAULT 2.50,
    `enable_coupons` BOOLEAN DEFAULT TRUE,
    `allow_table_ordering` BOOLEAN DEFAULT TRUE,
    `opening_time` VARCHAR(10) DEFAULT '09:00 AM',
    `closing_time` VARCHAR(10) DEFAULT '11:00 PM',
    `auto_deduct_inventory` BOOLEAN DEFAULT TRUE,
    `currency_symbol` VARCHAR(10) DEFAULT '₹',
    `contact_phone` VARCHAR(30) NULL,
    `contact_email` VARCHAR(100) NULL,
    `address` TEXT NULL,
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Users (Super Admin, Restaurant Admin, Waiter, Kitchen Staff)
DROP TABLE IF EXISTS `users`;
CREATE TABLE `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NULL,
    `full_name` VARCHAR(120) NOT NULL,
    `email` VARCHAR(120) NOT NULL UNIQUE,
    `hashed_password` VARCHAR(255) NOT NULL,
    `role` VARCHAR(30) NOT NULL DEFAULT 'waiter',
    `phone` VARCHAR(30) NULL,
    `is_active` BOOLEAN DEFAULT TRUE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_user_email` (`email`),
    INDEX `idx_user_role` (`role`),
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Restaurant Tables
DROP TABLE IF EXISTS `restaurant_tables`;
CREATE TABLE `restaurant_tables` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `table_number` VARCHAR(50) NOT NULL,
    `capacity` INT DEFAULT 4,
    `floor` VARCHAR(50) DEFAULT 'Main Dining Area',
    `qr_code_token` VARCHAR(64) NOT NULL UNIQUE,
    `qr_image_path` VARCHAR(255) NULL,
    `status` VARCHAR(30) DEFAULT 'available',
    `is_active` BOOLEAN DEFAULT TRUE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_table_token` (`qr_code_token`),
    INDEX `idx_table_status` (`status`),
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Table Sessions
DROP TABLE IF EXISTS `table_sessions`;
CREATE TABLE `table_sessions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `table_id` INT NOT NULL,
    `session_token` VARCHAR(64) NOT NULL UNIQUE,
    `status` VARCHAR(20) DEFAULT 'active',
    `started_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `closed_at` DATETIME NULL,
    `total_amount` DECIMAL(10,2) DEFAULT 0.00,
    `paid_amount` DECIMAL(10,2) DEFAULT 0.00,
    INDEX `idx_sess_token` (`session_token`),
    INDEX `idx_sess_status` (`status`),
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`table_id`) REFERENCES `restaurant_tables`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Menu Categories
DROP TABLE IF EXISTS `menu_categories`;
CREATE TABLE `menu_categories` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `name` VARCHAR(100) NOT NULL,
    `description` TEXT NULL,
    `icon_name` VARCHAR(50) DEFAULT 'utensils',
    `display_order` INT DEFAULT 0,
    `is_active` BOOLEAN DEFAULT TRUE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Menu Items
DROP TABLE IF EXISTS `menu_items`;
CREATE TABLE `menu_items` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `category_id` INT NOT NULL,
    `name` VARCHAR(150) NOT NULL,
    `description` TEXT NULL,
    `base_price` DECIMAL(10,2) NOT NULL,
    `is_veg` BOOLEAN DEFAULT TRUE,
    `is_available` BOOLEAN DEFAULT TRUE,
    `is_bestseller` BOOLEAN DEFAULT FALSE,
    `image_url` VARCHAR(255) NULL,
    `preparation_time_minutes` INT DEFAULT 15,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_menu_name` (`name`),
    INDEX `idx_menu_cat` (`category_id`),
    INDEX `idx_menu_avail` (`is_available`),
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`category_id`) REFERENCES `menu_categories`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Food Variants (Portions e.g. Small, Large, Double Patty)
DROP TABLE IF EXISTS `food_variants`;
CREATE TABLE `food_variants` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `menu_item_id` INT NOT NULL,
    `name` VARCHAR(100) NOT NULL,
    `price_adjustment` DECIMAL(10,2) DEFAULT 0.00,
    `is_default` BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (`menu_item_id`) REFERENCES `menu_items`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Food Add-ons (Extra cheese, bacon, dips)
DROP TABLE IF EXISTS `food_addons`;
CREATE TABLE `food_addons` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `name` VARCHAR(100) NOT NULL,
    `price` DECIMAL(10,2) DEFAULT 0.00,
    `is_available` BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Menu Item Addons Mapping
DROP TABLE IF EXISTS `menu_item_addons`;
CREATE TABLE `menu_item_addons` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `menu_item_id` INT NOT NULL,
    `addon_id` INT NOT NULL,
    FOREIGN KEY (`menu_item_id`) REFERENCES `menu_items`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`addon_id`) REFERENCES `food_addons`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Orders
DROP TABLE IF EXISTS `orders`;
CREATE TABLE `orders` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `order_number` VARCHAR(50) NOT NULL UNIQUE,
    `restaurant_id` INT NOT NULL,
    `table_id` INT NULL,
    `session_id` INT NULL,
    `customer_name` VARCHAR(100) DEFAULT 'Guest Customer',
    `customer_phone` VARCHAR(30) NULL,
    `customer_email` VARCHAR(100) NULL,
    `status` VARCHAR(30) DEFAULT 'pending',
    `cancel_reason` TEXT NULL,
    `special_instructions` TEXT NULL,
    `subtotal` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `tax_amount` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `service_charge` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `discount_amount` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `tip_amount` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `total_amount` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `payment_status` VARCHAR(30) DEFAULT 'unpaid',
    `estimated_prep_time` INT DEFAULT 20,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_order_num` (`order_number`),
    INDEX `idx_order_status` (`status`),
    INDEX `idx_order_pay_status` (`payment_status`),
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`table_id`) REFERENCES `restaurant_tables`(`id`) ON DELETE SET NULL,
    FOREIGN KEY (`session_id`) REFERENCES `table_sessions`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. Order Items (Historical Snapshot)
DROP TABLE IF EXISTS `order_items`;
CREATE TABLE `order_items` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `order_id` INT NOT NULL,
    `menu_item_id` INT NULL,
    `variant_id` INT NULL,
    `item_name` VARCHAR(150) NOT NULL,
    `variant_name` VARCHAR(100) NULL,
    `unit_price` DECIMAL(10,2) NOT NULL,
    `quantity` INT NOT NULL DEFAULT 1,
    `subtotal` DECIMAL(10,2) NOT NULL,
    `spice_level` VARCHAR(30) DEFAULT 'Medium',
    `special_instructions` TEXT NULL,
    `status` VARCHAR(30) DEFAULT 'pending',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`menu_item_id`) REFERENCES `menu_items`(`id`) ON DELETE SET NULL,
    FOREIGN KEY (`variant_id`) REFERENCES `food_variants`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. Order Item Addons (Historical Snapshot)
DROP TABLE IF EXISTS `order_item_addons`;
CREATE TABLE `order_item_addons` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `order_item_id` INT NOT NULL,
    `addon_id` INT NULL,
    `addon_name` VARCHAR(100) NOT NULL,
    `addon_price` DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (`order_item_id`) REFERENCES `order_items`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`addon_id`) REFERENCES `food_addons`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. Order Status History
DROP TABLE IF EXISTS `order_status_history`;
CREATE TABLE `order_status_history` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `order_id` INT NOT NULL,
    `previous_status` VARCHAR(30) NULL,
    `new_status` VARCHAR(30) NOT NULL,
    `changed_by_user_id` INT NULL,
    `notes` TEXT NULL,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`changed_by_user_id`) REFERENCES `users`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. Payments
DROP TABLE IF EXISTS `payments`;
CREATE TABLE `payments` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `order_id` INT NULL,
    `session_id` INT NULL,
    `amount` DECIMAL(10,2) NOT NULL,
    `tip_amount` DECIMAL(10,2) DEFAULT 0.00,
    `payment_method` VARCHAR(30) DEFAULT 'cash',
    `payment_status` VARCHAR(30) DEFAULT 'completed',
    `transaction_reference` VARCHAR(100) NULL,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE SET NULL,
    FOREIGN KEY (`session_id`) REFERENCES `table_sessions`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. Waiter Calls
DROP TABLE IF EXISTS `waiter_calls`;
CREATE TABLE `waiter_calls` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `table_id` INT NOT NULL,
    `session_id` INT NULL,
    `call_type` VARCHAR(30) DEFAULT 'waiter',
    `status` VARCHAR(30) DEFAULT 'pending',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `resolved_at` DATETIME NULL,
    `resolved_by_user_id` INT NULL,
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`table_id`) REFERENCES `restaurant_tables`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`session_id`) REFERENCES `table_sessions`(`id`) ON DELETE SET NULL,
    FOREIGN KEY (`resolved_by_user_id`) REFERENCES `users`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 17. Reviews
DROP TABLE IF EXISTS `reviews`;
CREATE TABLE `reviews` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `order_id` INT NULL,
    `table_id` INT NULL,
    `food_rating` INT NOT NULL DEFAULT 5,
    `service_rating` INT NOT NULL DEFAULT 5,
    `comment` TEXT NULL,
    `customer_name` VARCHAR(100) DEFAULT 'Guest',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE SET NULL,
    FOREIGN KEY (`table_id`) REFERENCES `restaurant_tables`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 18. Coupons
DROP TABLE IF EXISTS `coupons`;
CREATE TABLE `coupons` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `code` VARCHAR(50) NOT NULL,
    `discount_type` VARCHAR(20) DEFAULT 'percentage',
    `discount_value` DECIMAL(10,2) NOT NULL,
    `min_order_value` DECIMAL(10,2) DEFAULT 0.00,
    `max_discount` DECIMAL(10,2) DEFAULT 500.00,
    `valid_from` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `valid_until` DATETIME NULL,
    `is_active` BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 19. Inventory Items
DROP TABLE IF EXISTS `inventory_items`;
CREATE TABLE `inventory_items` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `restaurant_id` INT NOT NULL,
    `name` VARCHAR(120) NOT NULL,
    `sku` VARCHAR(50) NULL,
    `current_stock` DECIMAL(10,2) DEFAULT 0.00,
    `minimum_stock` DECIMAL(10,2) DEFAULT 5.00,
    `unit` VARCHAR(20) DEFAULT 'pcs',
    `cost_per_unit` DECIMAL(10,2) DEFAULT 0.00,
    `last_restocked_at` DATETIME NULL,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`restaurant_id`) REFERENCES `restaurants`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 20. Recipes (Linking Menu Items to Raw Ingredients)
DROP TABLE IF EXISTS `recipes`;
CREATE TABLE `recipes` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `menu_item_id` INT NOT NULL,
    `inventory_item_id` INT NOT NULL,
    `quantity_required` DECIMAL(10,3) DEFAULT 1.000,
    FOREIGN KEY (`menu_item_id`) REFERENCES `menu_items`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`inventory_item_id`) REFERENCES `inventory_items`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 21. Inventory Transactions
DROP TABLE IF EXISTS `inventory_transactions`;
CREATE TABLE `inventory_transactions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `inventory_item_id` INT NOT NULL,
    `transaction_type` VARCHAR(30) NOT NULL,
    `quantity` DECIMAL(10,3) NOT NULL,
    `reference_id` VARCHAR(64) NULL,
    `notes` TEXT NULL,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`inventory_item_id`) REFERENCES `inventory_items`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;
