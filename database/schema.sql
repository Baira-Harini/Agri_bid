-- =====================================================================
-- AgriBid AI - MySQL Database Schema
-- Database: agribid_ai
-- =====================================================================
-- NOTE: The Flask app creates these same tables automatically via
-- SQLAlchemy (`flask init-db`). This script is provided so you can also
-- inspect / create the schema directly in MySQL Workbench or the CLI,
-- and so the deliverable includes a standalone SQL schema as required.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS agribid_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE agribid_ai;

-- ---------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('farmer', 'buyer', 'admin') NOT NULL,
    is_blocked BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_users_role (role)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- farmers
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS farmers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    mobile VARCHAR(20) NOT NULL,
    address VARCHAR(255),
    village VARCHAR(120),
    state VARCHAR(120),
    land_area FLOAT DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_farmers_state (state)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- buyers
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS buyers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    company_name VARCHAR(150),
    buyer_name VARCHAR(120) NOT NULL,
    mobile VARCHAR(20) NOT NULL,
    location VARCHAR(150),
    buyer_type ENUM('wholesaler','retailer','exporter','processor','individual') DEFAULT 'individual',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_buyers_location (location),
    INDEX idx_buyers_type (buyer_type)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- crops
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS crops (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    variety VARCHAR(120),
    quantity_kg FLOAT DEFAULT 0,
    image_path VARCHAR(255),
    grade VARCHAR(5),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    INDEX idx_crops_farmer (farmer_id),
    INDEX idx_crops_name (name)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- crop_recommendations
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS crop_recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT,
    soil_type VARCHAR(60),
    location VARCHAR(120),
    season VARCHAR(30),
    rainfall FLOAT,
    temperature FLOAT,
    recommended_crop VARCHAR(120),
    expected_profit FLOAT,
    demand_score FLOAT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- demand_forecasts
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS demand_forecasts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(120),
    region VARCHAR(120),
    demand_score FLOAT,
    demand_level VARCHAR(20),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_demand_crop_region (crop_name, region)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- auctions
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS auctions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    crop_id INT,
    crop_name VARCHAR(120) NOT NULL,
    quantity_kg FLOAT NOT NULL,
    minimum_price FLOAT NOT NULL,
    image_path VARCHAR(255),
    status ENUM('open','closed') DEFAULT 'open',
    winning_bid_id INT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    closes_at DATETIME,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    FOREIGN KEY (crop_id) REFERENCES crops(id) ON DELETE SET NULL,
    INDEX idx_auctions_status (status),
    INDEX idx_auctions_closes_at (closes_at)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- bids
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bids (
    id INT AUTO_INCREMENT PRIMARY KEY,
    auction_id INT NOT NULL,
    buyer_id INT NOT NULL,
    amount FLOAT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (auction_id) REFERENCES auctions(id) ON DELETE CASCADE,
    FOREIGN KEY (buyer_id) REFERENCES buyers(id) ON DELETE CASCADE,
    INDEX idx_bids_auction (auction_id),
    INDEX idx_bids_amount (amount)
) ENGINE=InnoDB;

ALTER TABLE auctions
    ADD CONSTRAINT fk_winning_bid FOREIGN KEY (winning_bid_id) REFERENCES bids(id) ON DELETE SET NULL;

-- ---------------------------------------------------------------------
-- orders
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_id INT NOT NULL,
    farmer_id INT NOT NULL,
    crop_id INT,
    source ENUM('auction','marketplace','waste_rescue') DEFAULT 'marketplace',
    quantity_kg FLOAT NOT NULL,
    total_amount FLOAT NOT NULL,
    status ENUM('pending','confirmed','delivered','cancelled') DEFAULT 'pending',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (buyer_id) REFERENCES buyers(id) ON DELETE CASCADE,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    FOREIGN KEY (crop_id) REFERENCES crops(id) ON DELETE SET NULL,
    INDEX idx_orders_status (status)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- transactions
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    amount FLOAT NOT NULL,
    payment_method VARCHAR(50) DEFAULT 'demo',
    status ENUM('success','pending','failed') DEFAULT 'success',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- ratings
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ratings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    buyer_id INT NOT NULL,
    order_id INT,
    stars INT NOT NULL CHECK (stars BETWEEN 1 AND 5),
    comment VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    FOREIGN KEY (buyer_id) REFERENCES buyers(id) ON DELETE CASCADE,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- reputation_scores
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS reputation_scores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL UNIQUE,
    completed_orders INT DEFAULT 0,
    average_rating FLOAT DEFAULT 0,
    quality_consistency FLOAT DEFAULT 0,
    trust_score FLOAT DEFAULT 0,
    badge VARCHAR(30) DEFAULT 'New Seller',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- quality_reports
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS quality_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crop_id INT,
    image_path VARCHAR(255),
    sharpness_score FLOAT,
    color_uniformity FLOAT,
    defect_score FLOAT,
    grade VARCHAR(5),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (crop_id) REFERENCES crops(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- collective_groups
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS collective_groups (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    crop_focus VARCHAR(120),
    created_by INT NOT NULL,
    total_quantity_kg FLOAT DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES farmers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- group_members
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS group_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL,
    farmer_id INT NOT NULL,
    contributed_kg FLOAT DEFAULT 0,
    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (group_id) REFERENCES collective_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    UNIQUE KEY uq_group_farmer (group_id, farmer_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- waste_rescue
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS waste_rescue (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    crop_name VARCHAR(120) NOT NULL,
    quantity_kg FLOAT NOT NULL,
    discount_price FLOAT NOT NULL,
    destination ENUM('discount_sale','ngo','processing_unit') DEFAULT 'discount_sale',
    status ENUM('available','claimed') DEFAULT 'available',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    INDEX idx_waste_status (status)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- notifications
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    message VARCHAR(255) NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_notifications_user (user_id, is_read)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- INNOVATION MODULE TABLES
-- ---------------------------------------------------------------------

-- Module 1: AI Negotiation Assistant
CREATE TABLE IF NOT EXISTS negotiation_recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    buyer_id INT NOT NULL,
    crop_name VARCHAR(120) NOT NULL,
    quantity_kg FLOAT NOT NULL,
    farmer_asking_price FLOAT NOT NULL,
    recommended_price FLOAT NOT NULL,
    acceptance_probability FLOAT NOT NULL,
    strategy TEXT,
    counter_offer FLOAT,
    explanation_json TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    FOREIGN KEY (buyer_id) REFERENCES buyers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Module 2: AI Auction Success Predictor
CREATE TABLE IF NOT EXISTS auction_success_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    auction_id INT,
    crop_name VARCHAR(120) NOT NULL,
    quantity_kg FLOAT NOT NULL,
    reserve_price FLOAT NOT NULL,
    quality_grade VARCHAR(5),
    duration_hours INT,
    success_score FLOAT NOT NULL,
    recommendations_json TEXT,
    explanation_json TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    FOREIGN KEY (auction_id) REFERENCES auctions(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Module 3: AI Cooperative Group Formation
CREATE TABLE IF NOT EXISTS cooperative_group_suggestions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(120) NOT NULL,
    region VARCHAR(120) NOT NULL,
    farmer_ids_csv VARCHAR(500) NOT NULL,
    farmer_count INT NOT NULL,
    total_quantity_kg FLOAT NOT NULL,
    estimated_profit_uplift_pct FLOAT NOT NULL,
    reasoning TEXT,
    explanation_json TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_coop_crop_region (crop_name, region)
) ENGINE=InnoDB;

-- Module 4: Carbon-Friendly Buyer Recommendation Engine
CREATE TABLE IF NOT EXISTS buyer_recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    buyer_id INT NOT NULL,
    crop_name VARCHAR(120) NOT NULL,
    quantity_kg FLOAT NOT NULL,
    distance_km FLOAT NOT NULL,
    estimated_carbon_kg FLOAT NOT NULL,
    estimated_profit FLOAT NOT NULL,
    sustainability_score FLOAT NOT NULL,
    overall_score FLOAT NOT NULL,
    explanation_json TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    FOREIGN KEY (buyer_id) REFERENCES buyers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Module 5: Smart Unsold Produce Rescue Chain
CREATE TABLE IF NOT EXISTS rescue_chain_recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    waste_rescue_id INT,
    crop_name VARCHAR(120) NOT NULL,
    quantity_kg FLOAT NOT NULL,
    quality_grade VARCHAR(5),
    recommended_destination VARCHAR(30) NOT NULL,
    destination_scores_json TEXT,
    explanation_json TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE,
    FOREIGN KEY (waste_rescue_id) REFERENCES waste_rescue(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Predefined admin account
-- Password below is a placeholder bcrypt/werkzeug hash for 'Admin@123'.
-- It's easier and safer to instead run `flask init-db`, which creates
-- this account correctly using the app's password hashing function.
-- ---------------------------------------------------------------------
-- INSERT INTO users (email, password_hash, role) VALUES
-- ('admin@agribid.ai', '<generated-by-flask-init-db>', 'admin');
