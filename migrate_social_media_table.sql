-- Script de migración para actualizar la tabla professional_social_media
-- de estructura antigua (columnas fijas) a estructura nueva (platform, url)
-- Ejecutar: mysql -u root -p fitness < migrate_social_media_table.sql

USE fitness;

-- Verificar si la tabla tiene la estructura antigua
SET @has_old_structure = (
    SELECT COUNT(*) FROM information_schema.COLUMNS 
    WHERE TABLE_SCHEMA = 'fitness' 
    AND TABLE_NAME = 'professional_social_media' 
    AND COLUMN_NAME = 'instagram'
);

-- Si tiene estructura antigua, migrar
SET @migration_needed = IF(@has_old_structure > 0, 1, 0);

-- Crear tabla temporal con nueva estructura
CREATE TABLE IF NOT EXISTS professional_social_media_new (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    platform VARCHAR(50) NOT NULL,
    url VARCHAR(500) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id_usuario) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_platform (platform),
    UNIQUE KEY unique_user_platform (user_id, platform)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Migrar datos de estructura antigua a nueva (solo si es necesario)
-- Instagram
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'instagram', instagram, created_at, updated_at
FROM professional_social_media
WHERE instagram IS NOT NULL AND instagram != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- TikTok
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'tiktok', tiktok, created_at, updated_at
FROM professional_social_media
WHERE tiktok IS NOT NULL AND tiktok != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- YouTube
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'youtube', youtube, created_at, updated_at
FROM professional_social_media
WHERE youtube IS NOT NULL AND youtube != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- Twitter
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'twitter', twitter, created_at, updated_at
FROM professional_social_media
WHERE twitter IS NOT NULL AND twitter != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- Facebook
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'facebook', facebook, created_at, updated_at
FROM professional_social_media
WHERE facebook IS NOT NULL AND facebook != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- LinkedIn
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'linkedin', linkedin, created_at, updated_at
FROM professional_social_media
WHERE linkedin IS NOT NULL AND linkedin != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- Website
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'website', website, created_at, updated_at
FROM professional_social_media
WHERE website IS NOT NULL AND website != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- WhatsApp
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'whatsapp', whatsapp, created_at, updated_at
FROM professional_social_media
WHERE whatsapp IS NOT NULL AND whatsapp != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- Telegram
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'telegram', telegram, created_at, updated_at
FROM professional_social_media
WHERE telegram IS NOT NULL AND telegram != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- Snapchat
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'snapchat', snapchat, created_at, updated_at
FROM professional_social_media
WHERE snapchat IS NOT NULL AND snapchat != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- Pinterest
INSERT INTO professional_social_media_new (user_id, platform, url, created_at, updated_at)
SELECT user_id, 'pinterest', pinterest, created_at, updated_at
FROM professional_social_media
WHERE pinterest IS NOT NULL AND pinterest != ''
ON DUPLICATE KEY UPDATE url = VALUES(url), updated_at = VALUES(updated_at);

-- Eliminar tabla antigua y renombrar la nueva
DROP TABLE IF EXISTS professional_social_media;
RENAME TABLE professional_social_media_new TO professional_social_media;

SELECT '=== MIGRACIÓN COMPLETADA ===' AS '';
SELECT 'Tabla professional_social_media migrada exitosamente a nueva estructura' AS '';
SELECT COUNT(*) as 'Total registros migrados' FROM professional_social_media;






