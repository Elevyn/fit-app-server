-- Script para corregir la tabla centers y crear tabla de relación usuario-centro
-- Ejecutar: mysql -u root -p fitness < fix_centers_table.sql

USE fitness;

-- ============================================
-- PARTE 1: Eliminar columnas manager_first_name y manager_last_name de centers
-- ============================================

-- Eliminar manager_last_name primero (depende de manager_first_name)
ALTER TABLE centers 
DROP COLUMN IF EXISTS manager_last_name;

-- Eliminar manager_first_name
ALTER TABLE centers 
DROP COLUMN IF EXISTS manager_first_name;

-- ============================================
-- PARTE 2: Añadir columna de imagen a centers
-- ============================================

-- Añadir columna image (imagen del centro)
ALTER TABLE centers 
ADD COLUMN image VARCHAR(255) NULL AFTER business_name;

-- ============================================
-- PARTE 3: Crear tabla de relación usuario-centro
-- ============================================

CREATE TABLE IF NOT EXISTS center_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    center_id INT NOT NULL,
    user_id INT NOT NULL,
    role ENUM('manager', 'admin', 'staff', 'member') DEFAULT 'member' COMMENT 'Rol del usuario en el centro',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (center_id) REFERENCES centers(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id_usuario) ON DELETE CASCADE,
    UNIQUE KEY unique_center_user (center_id, user_id),
    INDEX idx_center_id (center_id),
    INDEX idx_user_id (user_id),
    INDEX idx_role (role),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- PARTE 4: Verificar estructura de las tablas
-- ============================================

-- Mostrar estructura de la tabla centers (actualizada)
SELECT '=== ESTRUCTURA DE LA TABLA centers (ACTUALIZADA) ===' AS '';
DESCRIBE centers;

-- Mostrar estructura de la tabla center_users (nueva)
SELECT '=== ESTRUCTURA DE LA TABLA center_users (NUEVA) ===' AS '';
DESCRIBE center_users;

-- Mostrar todas las tablas relacionadas
SELECT '=== TABLAS RELACIONADAS ===' AS '';
SHOW TABLES LIKE '%center%';









