-- Script para identificar y corregir usernames duplicados entre users y centers

-- 1. Identificar duplicados
SELECT 
    u.id_usuario,
    u.username as user_username,
    u.email as user_email,
    c.id as center_id,
    c.userName as center_userName,
    c.business_name,
    c.manager_email
FROM users u
INNER JOIN centers c ON LOWER(TRIM(u.username)) = LOWER(TRIM(c.userName))
WHERE u.username IS NOT NULL 
  AND c.userName IS NOT NULL
  AND u.username != ''
  AND c.userName != '';

-- 2. Para corregir, necesitamos cambiar el userName del centro
-- Opción 1: Cambiar el userName del centro añadiendo un sufijo único
-- UPDATE centers c
-- INNER JOIN users u ON LOWER(TRIM(u.username)) = LOWER(TRIM(c.userName))
-- SET c.userName = CONCAT(LOWER(TRIM(c.userName)), '_center_', c.id)
-- WHERE u.username IS NOT NULL 
--   AND c.userName IS NOT NULL
--   AND u.username != ''
--   AND c.userName != '';

-- Opción 2: Cambiar el userName del centro a NULL (requiere que el campo permita NULL)
-- UPDATE centers c
-- INNER JOIN users u ON LOWER(TRIM(u.username)) = LOWER(TRIM(c.userName))
-- SET c.userName = NULL
-- WHERE u.username IS NOT NULL 
--   AND c.userName IS NOT NULL
--   AND u.username != ''
--   AND c.userName != '';









