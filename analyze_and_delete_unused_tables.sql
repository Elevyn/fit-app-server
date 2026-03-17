-- Script para analizar y eliminar tablas no utilizadas
-- Basado en el análisis del código fuente

USE fitness;

-- ============================================
-- TABLAS QUE SÍ SE USAN EN EL CÓDIGO:
-- ============================================
-- 1. users - Usuarios del sistema
-- 2. encuestas - Encuestas creadas
-- 3. preguntas - Preguntas de las encuestas
-- 4. respuestas - Respuestas a las preguntas
-- 5. verification_codes - Códigos de verificación de email
-- 6. password_resets - Códigos de reseteo de contraseña
-- 7. experiences - Experiencias 360 (si se usa)
-- 8. media_360 - Media para experiencias 360 (si se usa)
-- 9. hotspots - Hotspots en experiencias 360 (si se usa)
-- 10. hotspot_documents - Documentos de hotspots (si se usa)
-- 11. discount_codes - Códigos de descuento (si se usa)
-- 12. user_survey_permissions - Permisos de usuarios para encuestas

-- ============================================
-- PASO 1: Listar todas las tablas existentes
-- ============================================
SHOW TABLES;

-- ============================================
-- PASO 2: Verificar tablas antes de eliminar
-- ============================================
-- Ejecuta este comando para ver el contenido de cada tabla antes de eliminarla:
-- SELECT COUNT(*) FROM nombre_tabla;

-- ============================================
-- PASO 3: Eliminar tablas NO utilizadas
-- ============================================
-- IMPORTANTE: Descomenta solo las líneas de las tablas que quieres eliminar
-- después de verificar que NO están en la lista de tablas usadas arriba

-- Ejemplo de cómo eliminar una tabla (NO EJECUTAR SIN VERIFICAR):
-- DROP TABLE IF EXISTS nombre_tabla_no_usada;

-- ============================================
-- TABLAS QUE PROBABLEMENTE NO SE USAN:
-- ============================================
-- Si encuentras alguna de estas tablas y no están en la lista de "TABLAS QUE SÍ SE USAN",
-- puedes eliminarlas descomentando la línea correspondiente:

-- DROP TABLE IF EXISTS notifications;
-- DROP TABLE IF EXISTS subscriptions;
-- DROP TABLE IF EXISTS payments;
-- DROP TABLE IF EXISTS admin_logs;
-- DROP TABLE IF EXISTS sessions;
-- DROP TABLE IF EXISTS logs;
-- DROP TABLE IF EXISTS temp_data;
-- DROP TABLE IF EXISTS cache;
-- DROP TABLE IF EXISTS old_encuestas;
-- DROP TABLE IF EXISTS old_users;
-- DROP TABLE IF EXISTS backup_*;

-- ============================================
-- INSTRUCCIONES:
-- ============================================
-- 1. Ejecuta primero: SHOW TABLES; para ver todas las tablas
-- 2. Compara con la lista de "TABLAS QUE SÍ SE USAN" arriba
-- 3. Para cada tabla que NO esté en esa lista, verifica si tiene datos importantes
-- 4. Si estás seguro de que no se usa, descomenta la línea DROP TABLE correspondiente
-- 5. Ejecuta el script completo

