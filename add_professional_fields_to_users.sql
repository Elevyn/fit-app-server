-- Script para añadir campos de profesionales a la tabla users existente
-- Ejecutar: mysql -u root -p fitness < add_professional_fields_to_users.sql
-- NOTA: Si alguna columna ya existe, se mostrará un error pero puedes continuar con las demás

USE fitness;

-- Añadir campos para profesionales individuales
-- Si alguna columna ya existe, se mostrará un error pero puedes ignorarlo y continuar

ALTER TABLE users 
ADD COLUMN first_name VARCHAR(100) NULL AFTER name;

ALTER TABLE users 
ADD COLUMN last_name VARCHAR(100) NULL AFTER first_name;

ALTER TABLE users 
ADD COLUMN phone VARCHAR(20) NULL AFTER email;

ALTER TABLE users 
ADD COLUMN username VARCHAR(50) NULL AFTER phone;

-- Crear índice único para username si no existe
CREATE UNIQUE INDEX idx_username_unique ON users(username);

ALTER TABLE users 
ADD COLUMN how_did_you_know VARCHAR(50) NULL AFTER username;

ALTER TABLE users 
ADD COLUMN profile_photo VARCHAR(255) NULL AFTER how_did_you_know;

ALTER TABLE users 
ADD COLUMN has_privacy_policy BOOLEAN DEFAULT FALSE AFTER profile_photo;

ALTER TABLE users 
ADD COLUMN has_data_authority BOOLEAN DEFAULT FALSE AFTER has_privacy_policy;

ALTER TABLE users 
ADD COLUMN user_type ENUM('regular', 'individual', 'center') DEFAULT 'regular' AFTER has_data_authority;

-- Añadir campos específicos para centros deportivos
ALTER TABLE users 
ADD COLUMN business_name VARCHAR(255) NULL AFTER user_type;

ALTER TABLE users 
ADD COLUMN manager_first_name VARCHAR(100) NULL AFTER business_name;

ALTER TABLE users 
ADD COLUMN manager_last_name VARCHAR(100) NULL AFTER manager_first_name;

ALTER TABLE users 
ADD COLUMN manager_email VARCHAR(255) NULL AFTER manager_last_name;

ALTER TABLE users 
ADD COLUMN manager_phone VARCHAR(20) NULL AFTER manager_email;

-- Crear índices para mejorar el rendimiento de las consultas (ignorar error si ya existen)
CREATE INDEX idx_username ON users(username);
CREATE INDEX idx_user_type ON users(user_type);
CREATE INDEX idx_phone ON users(phone);

-- Verificar que los campos se añadieron correctamente
DESCRIBE users;

