-- AgroVision AI Database Schema
-- Compatible with SQLite 3 and MySQL 8+ (adjust AUTO_INCREMENT vs AUTOINCREMENT if running raw DDL on SQLite)

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL UNIQUE,
    role VARCHAR(32) NOT NULL DEFAULT 'farmer',
    preferred_language VARCHAR(8) NOT NULL DEFAULT 'en',
    location VARCHAR(120) DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crops (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE,
    scientific_name VARCHAR(150) NOT NULL,
    category VARCHAR(60) NOT NULL,
    optimal_temp_min FLOAT NOT NULL,
    optimal_temp_max FLOAT NOT NULL,
    optimal_humidity_min FLOAT NOT NULL,
    optimal_humidity_max FLOAT NOT NULL,
    optimal_ph_min FLOAT NOT NULL DEFAULT 5.5,
    optimal_ph_max FLOAT NOT NULL DEFAULT 7.0,
    soil_types TEXT NOT NULL,
    growing_season VARCHAR(120) NOT NULL,
    description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS diseases (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    crop_id INTEGER NOT NULL,
    plantvillage_label VARCHAR(160) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    pathogen_scientific_name VARCHAR(180) NOT NULL,
    pathogen_type VARCHAR(60) NOT NULL,
    is_healthy BOOLEAN NOT NULL DEFAULT FALSE,
    description TEXT NOT NULL,
    visual_symptoms TEXT NOT NULL,
    early_symptoms TEXT NOT NULL,
    advanced_symptoms TEXT NOT NULL,
    causes_and_transmission TEXT NOT NULL,
    favorable_conditions TEXT NOT NULL,
    affected_parts VARCHAR(255) NOT NULL,
    severity_levels_guide TEXT NOT NULL,
    organic_management TEXT NOT NULL,
    cultural_management TEXT NOT NULL,
    biological_control TEXT NOT NULL,
    chemical_control_info TEXT NOT NULL,
    prevention_tips TEXT NOT NULL,
    favorable_temp_min FLOAT DEFAULT 15.0,
    favorable_temp_max FLOAT DEFAULT 30.0,
    favorable_humidity_min FLOAT DEFAULT 70.0,
    source_reference VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (crop_id) REFERENCES crops(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS treatments (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    disease_id INTEGER NOT NULL,
    crop_name VARCHAR(100) NOT NULL,
    non_chemical_management TEXT NOT NULL,
    organic_options TEXT NOT NULL,
    biological_control TEXT NOT NULL,
    active_ingredients TEXT NOT NULL,
    verified_product_examples TEXT NOT NULL,
    registration_and_label_notes TEXT NOT NULL,
    application_restrictions TEXT NOT NULL,
    safety_precautions TEXT NOT NULL,
    phi_interval VARCHAR(180) NOT NULL,
    rei_interval VARCHAR(180) NOT NULL,
    source_name VARCHAR(180) NOT NULL,
    source_url VARCHAR(255) NOT NULL,
    is_verified BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (disease_id) REFERENCES diseases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS detection_records (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    user_id INTEGER NULL,
    crop_selected VARCHAR(100) DEFAULT 'Auto-Detect',
    predicted_crop VARCHAR(100) NOT NULL,
    predicted_disease VARCHAR(160) NOT NULL,
    plantvillage_label VARCHAR(160) NOT NULL,
    is_healthy BOOLEAN NOT NULL,
    confidence FLOAT NOT NULL,
    top_predictions_json TEXT NOT NULL,
    severity_level VARCHAR(24) NOT NULL,
    severity_score FLOAT NOT NULL,
    severity_explanation TEXT NOT NULL,
    image_filename VARCHAR(255) NOT NULL,
    gradcam_filename VARCHAR(255) DEFAULT '',
    model_version VARCHAR(80) NOT NULL,
    notes TEXT DEFAULT '',
    review_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
