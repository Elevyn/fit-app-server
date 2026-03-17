-- Script para agregar el campo is_favorite a la tabla recipes
-- Ejecutar este script en MySQL/phpMyAdmin

-- Método 1: Intentar agregar la columna (si ya existe, dará error pero puedes ignorarlo)
-- O mejor aún, usar este método que verifica primero:

SET @dbname = DATABASE();
SET @tablename = 'recipes';
SET @columnname = 'is_favorite';
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
    WHERE
      (TABLE_SCHEMA = @dbname)
      AND (TABLE_NAME = @tablename)
      AND (COLUMN_NAME = @columnname)
  ) > 0,
  'SELECT 1',
  CONCAT('ALTER TABLE ', @tablename, ' ADD COLUMN ', @columnname, ' TINYINT(1) DEFAULT 0 COMMENT ''1 si es favorita, 0 si no'' AFTER video_source')
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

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
