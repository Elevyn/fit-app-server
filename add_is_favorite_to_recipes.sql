-- Script para agregar el campo is_favorite a la tabla recipes
-- Ejecutar este script en MySQL/phpMyAdmin

-- Verificar si la columna existe antes de agregarla (MySQL no soporta IF NOT EXISTS en ALTER TABLE)
-- Si la columna ya existe, este script dará un error que puedes ignorar

ALTER TABLE recipes 
ADD COLUMN is_favorite TINYINT(1) DEFAULT 0 COMMENT '1 si es favorita, 0 si no' 
AFTER video_source;

-- Actualizar la vista para incluir el campo is_favorite
CREATE OR REPLACE VIEW v_active_recipes AS
SELECT 
    r.*,
    COUNT(DISTINCT ri.id) as ingredients_count,
    COUNT(DISTINCT rs.id) as steps_count,
    COUNT(DISTINCT ru.id) as utensils_count
FROM recipes r
LEFT JOIN recipe_ingredients ri ON r.id = ri.recipe_id
LEFT JOIN recipe_steps rs ON r.id = rs.recipe_id
LEFT JOIN recipe_utensils ru ON r.id = ru.recipe_id
WHERE r.deleted_at IS NULL
GROUP BY r.id;
