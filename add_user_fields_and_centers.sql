-- Script para añadir campos faltantes en la tabla users y crear tabla de centros
-- Ejecutar: mysql -u root -p fitness < add_user_fields_and_centers.sql
-- NOTA: Si alguna columna ya existe, se mostrará un error "Duplicate column name" que puedes ignorar
--       El script continuará ejecutándose normalmente

USE fitness;

-- ============================================
-- PARTE 1: Añadir campos faltantes a la tabla users
-- ============================================

-- Añadir campo first_name (nombre) después de name
ALTER TABLE users 
ADD COLUMN first_name VARCHAR(100) NULL AFTER name;

-- Añadir campo apellido (last_name) después de first_name
ALTER TABLE users 
ADD COLUMN last_name VARCHAR(100) NULL AFTER first_name;

-- Añadir campo phone (teléfono) después de email
ALTER TABLE users 
ADD COLUMN phone VARCHAR(20) NULL AFTER email;

-- Añadir campo username después de phone
ALTER TABLE users 
ADD COLUMN username VARCHAR(50) NULL AFTER phone;

-- Añadir campo how_did_you_know (cómo se enteró)
ALTER TABLE users 
ADD COLUMN how_did_you_know VARCHAR(50) NULL AFTER username;

-- Añadir campo profile_photo (foto de perfil)
ALTER TABLE users 
ADD COLUMN profile_photo VARCHAR(255) NULL AFTER how_did_you_know;

-- Añadir campo has_privacy_policy (política de privacidad aceptada)
ALTER TABLE users 
ADD COLUMN has_privacy_policy BOOLEAN DEFAULT FALSE AFTER profile_photo;

-- Añadir campo has_data_authority (autoridad de datos aceptada)
ALTER TABLE users 
ADD COLUMN has_data_authority BOOLEAN DEFAULT FALSE AFTER has_privacy_policy;

-- Añadir campo user_type (tipo de usuario: regular, individual, center)
ALTER TABLE users 
ADD COLUMN user_type ENUM('regular', 'individual', 'center') DEFAULT 'regular' AFTER has_data_authority;

-- ============================================
-- PARTE 2: Campos específicos para centros deportivos en users
-- ============================================

-- Añadir campo business_name (nombre del negocio)
ALTER TABLE users 
ADD COLUMN business_name VARCHAR(255) NULL AFTER user_type;

-- Añadir campo manager_first_name (nombre del gerente)
ALTER TABLE users 
ADD COLUMN manager_first_name VARCHAR(100) NULL AFTER business_name;

-- Añadir campo manager_last_name (apellido del gerente)
ALTER TABLE users 
ADD COLUMN manager_last_name VARCHAR(100) NULL AFTER manager_first_name;

-- Añadir campo manager_email (email del gerente)
ALTER TABLE users 
ADD COLUMN manager_email VARCHAR(255) NULL AFTER manager_last_name;

-- Añadir campo manager_phone (teléfono del gerente)
ALTER TABLE users 
ADD COLUMN manager_phone VARCHAR(20) NULL AFTER manager_email;

-- ============================================
-- PARTE 3: Crear índices para mejorar el rendimiento
-- ============================================

-- Crear índice único para username (ignorar error si ya existe)
CREATE UNIQUE INDEX idx_username_unique ON users(username);

-- Crear índice para username
CREATE INDEX idx_username ON users(username);

-- Crear índice para user_type
CREATE INDEX idx_user_type ON users(user_type);

-- Crear índice para phone
CREATE INDEX idx_phone ON users(phone);

-- ============================================
-- PARTE 4: Crear tabla separada para centros
-- ============================================

CREATE TABLE IF NOT EXISTS centers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    business_name VARCHAR(255) NOT NULL,
    manager_first_name VARCHAR(100) NOT NULL,
    manager_last_name VARCHAR(100) NOT NULL,
    manager_email VARCHAR(255) NOT NULL,
    manager_phone VARCHAR(20) NOT NULL,
    address VARCHAR(255) NULL,
    city VARCHAR(100) NULL,
    state VARCHAR(100) NULL,
    postal_code VARCHAR(20) NULL,
    country VARCHAR(100) NULL DEFAULT 'España',
    website VARCHAR(255) NULL,
    description TEXT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id_usuario) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_business_name (business_name),
    INDEX idx_manager_email (manager_email),
    INDEX idx_is_active (is_active),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- PARTE 5: Verificar estructura de las tablas
-- ============================================

-- Mostrar estructura de la tabla users
SELECT '=== ESTRUCTURA DE LA TABLA users ===' AS '';
DESCRIBE users;

-- Mostrar estructura de la tabla centers
SELECT '=== ESTRUCTURA DE LA TABLA centers ===' AS '';
DESCRIBE centers;

-- Mostrar todas las tablas relacionadas
SELECT '=== TABLAS RELACIONADAS ===' AS '';
SHOW TABLES LIKE '%center%';
SHOW TABLES LIKE '%user%';
