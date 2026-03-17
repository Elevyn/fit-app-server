-- ============================================
-- Script para crear la tabla user_files en MySQL
-- ============================================
-- 
-- INSTRUCCIONES:
-- 1. Abre phpMyAdmin (http://localhost/phpmyadmin)
-- 2. Selecciona tu base de datos (probablemente 'fitness')
-- 3. Ve a la pestaña "SQL"
-- 4. Copia y pega este script completo
-- 5. Haz clic en "Continuar" o "Ejecutar"
--
-- O desde la línea de comandos:
-- mysql -u root -p fitness < create_user_files_table.sql
-- ============================================

-- Eliminar la tabla si existe (opcional, solo si quieres empezar de cero)
-- DROP TABLE IF EXISTS `user_files`;

-- Crear la tabla user_files
CREATE TABLE IF NOT EXISTS `user_files` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `file_name` VARCHAR(255) NOT NULL,
    `file_type` VARCHAR(50) NOT NULL,
    `file_size` BIGINT NOT NULL COMMENT 'Tamaño en bytes',
    `file_url` VARCHAR(500) NOT NULL COMMENT 'URL relativa del archivo',
    `file_path` VARCHAR(500) NOT NULL COMMENT 'Ruta completa del archivo en el servidor',
    `uploaded_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Agregar la foreign key (puede fallar si ya existe, es normal)
-- Si falla con error de que la constraint ya existe, ignóralo
SET @exist := (SELECT COUNT(*) FROM information_schema.table_constraints 
               WHERE constraint_schema = DATABASE() 
               AND constraint_name = 'fk_user_files_user_id' 
               AND table_name = 'user_files');

SET @sqlstmt := IF(@exist = 0, 
    'ALTER TABLE `user_files` 
     ADD CONSTRAINT `fk_user_files_user_id` 
     FOREIGN KEY (`user_id`) REFERENCES `users`(`id_usuario`) ON DELETE CASCADE',
    'SELECT "Foreign key ya existe" AS mensaje');

PREPARE stmt FROM @sqlstmt;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Verificar que la tabla se creó correctamente
SELECT 'Tabla user_files creada correctamente' AS mensaje;

-- Mostrar la estructura de la tabla
DESCRIBE `user_files`;
