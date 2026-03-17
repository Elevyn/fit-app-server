-- Script para crear tablas de profesionales en la base de datos fitness
-- Ejecutar: mysql -u root -p fitness < create_professionals_tables.sql

USE fitness;

-- Tabla para profesionales individuales
CREATE TABLE IF NOT EXISTS professionals_individual (
    id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    how_did_you_know VARCHAR(50),
    profile_photo VARCHAR(255),
    has_privacy_policy BOOLEAN DEFAULT FALSE,
    has_data_authority BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_email (email),
    INDEX idx_username (username),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla para centros deportivos
CREATE TABLE IF NOT EXISTS professionals_center (
    id INT AUTO_INCREMENT PRIMARY KEY,
    business_name VARCHAR(255) NOT NULL,
    manager_first_name VARCHAR(100) NOT NULL,
    manager_last_name VARCHAR(100) NOT NULL,
    manager_email VARCHAR(255) NOT NULL,
    manager_phone VARCHAR(20) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    how_did_you_know VARCHAR(50),
    profile_photo VARCHAR(255),
    has_privacy_policy BOOLEAN DEFAULT FALSE,
    has_data_authority BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_email (email),
    INDEX idx_username (username),
    INDEX idx_business_name (business_name),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla unificada para ambos tipos de profesionales (opcional, para consultas generales)
CREATE TABLE IF NOT EXISTS professionals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    type ENUM('individual', 'center') NOT NULL,
    individual_id INT NULL,
    center_id INT NULL,
    email VARCHAR(255) NOT NULL,
    username VARCHAR(50) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (individual_id) REFERENCES professionals_individual(id) ON DELETE CASCADE,
    FOREIGN KEY (center_id) REFERENCES professionals_center(id) ON DELETE CASCADE,
    INDEX idx_type (type),
    INDEX idx_email (email),
    INDEX idx_username (username),
    INDEX idx_created_at (created_at),
    UNIQUE KEY unique_individual (individual_id),
    UNIQUE KEY unique_center (center_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Verificar que las tablas se crearon correctamente
SHOW TABLES LIKE 'professionals%';











