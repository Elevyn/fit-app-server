-- ============================================
-- SCRIPT PARA ELIMINAR TABLAS NO UTILIZADAS
-- ============================================
-- Basado en análisis del código fuente del proyecto
-- Base de datos: fitness

USE fitness;

-- ============================================
-- TABLAS QUE SÍ SE USAN (NO ELIMINAR):
-- ============================================
-- 1. users - Usuarios del sistema
-- 2. encuestas - Encuestas creadas
-- 3. preguntas - Preguntas de las encuestas
-- 4. respuestas - Respuestas a las preguntas
-- 5. verification_codes - Códigos de verificación de email
-- 6. password_resets - Códigos de reseteo de contraseña
-- 7. experiences - Experiencias 360
-- 8. media_360 - Media para experiencias 360
-- 9. hotspots - Hotspots en experiencias 360
-- 10. hotspot_documents - Documentos de hotspots
-- 11. discount_codes - Códigos de descuento
-- 12. user_survey_permissions - Permisos de usuarios para encuestas

-- ============================================
-- PASO 1: Ver todas las tablas existentes
-- ============================================
SHOW TABLES;

-- ============================================
-- PASO 2: Verificar contenido de tablas antes de eliminar
-- ============================================
-- Ejecuta para cada tabla sospechosa:
-- SELECT COUNT(*) as total FROM nombre_tabla;
-- SELECT * FROM nombre_tabla LIMIT 5;

-- ============================================
-- PASO 3: ELIMINAR TABLAS NO UTILIZADAS
-- ============================================
-- IMPORTANTE: 
-- 1. Ejecuta primero SHOW TABLES; para ver todas las tablas
-- 2. Compara con la lista de "TABLAS QUE SÍ SE USAN" arriba
-- 3. Para cada tabla que NO esté en esa lista, verifica si tiene datos
-- 4. Solo descomenta las líneas de las tablas que quieres eliminar
-- 5. Ejecuta este script

-- Ejemplos de tablas que probablemente NO se usan (descomenta solo las que confirmes):
-- DROP TABLE IF EXISTS notifications;
-- DROP TABLE IF EXISTS notification_settings;
-- DROP TABLE IF EXISTS subscriptions;
-- DROP TABLE IF EXISTS subscription_plans;
-- DROP TABLE IF EXISTS payments;
-- DROP TABLE IF EXISTS payment_history;
-- DROP TABLE IF EXISTS admin_logs;
-- DROP TABLE IF EXISTS activity_logs;
-- DROP TABLE IF EXISTS sessions;
-- DROP TABLE IF EXISTS user_sessions;
-- DROP TABLE IF EXISTS logs;
-- DROP TABLE IF EXISTS error_logs;
-- DROP TABLE IF EXISTS temp_data;
-- DROP TABLE IF EXISTS temporary_data;
-- DROP TABLE IF EXISTS cache;
-- DROP TABLE IF EXISTS cached_data;
-- DROP TABLE IF EXISTS old_encuestas;
-- DROP TABLE IF EXISTS old_users;
-- DROP TABLE IF EXISTS backup_encuestas;
-- DROP TABLE IF EXISTS backup_users;
-- DROP TABLE IF EXISTS test_table;
-- DROP TABLE IF EXISTS test_users;
-- DROP TABLE IF EXISTS test_encuestas;

-- ============================================
-- INSTRUCCIONES DE USO:
-- ============================================
-- 1. Conéctate a MySQL: mysql -u root -p fitness
-- 2. Ejecuta: SHOW TABLES;
-- 3. Compara la lista con las tablas que SÍ se usan (arriba)
-- 4. Para cada tabla sospechosa, verifica: SELECT COUNT(*) FROM nombre_tabla;
-- 5. Si estás seguro de que no se usa, añade: DROP TABLE IF EXISTS nombre_tabla;
-- 6. Ejecuta el script completo

-- ============================================
-- BACKUP ANTES DE ELIMINAR (RECOMENDADO):
-- ============================================
-- Antes de eliminar tablas, crea un backup:
-- mysqldump -u root -p fitness > backup_before_cleanup.sql












