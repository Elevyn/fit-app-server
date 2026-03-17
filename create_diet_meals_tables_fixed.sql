-- Tabla para almacenar comidas individuales dentro de los menús
CREATE TABLE IF NOT EXISTS diet_meals (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    menu_id BIGINT NOT NULL,
    meal_name VARCHAR(255) NOT NULL,
    meal_type VARCHAR(50),
    meal_order INT DEFAULT 0,
    observaciones TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (menu_id) REFERENCES diet_menus(id) ON DELETE CASCADE,
    INDEX idx_menu_id (menu_id),
    INDEX idx_meal_order (menu_id, meal_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla para almacenar alimentos en las comidas
CREATE TABLE IF NOT EXISTS diet_meal_foods (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    meal_id BIGINT NOT NULL,
    food_id BIGINT NOT NULL,
    cantidad DECIMAL(10,2) DEFAULT 0,
    medicion VARCHAR(50) DEFAULT 'g',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (meal_id) REFERENCES diet_meals(id) ON DELETE CASCADE,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
    INDEX idx_meal_id (meal_id),
    INDEX idx_food_id (food_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Agregar columna meal_id a diet_menu_recipes para relacionar recetas con comidas
-- Verificar si la columna existe antes de agregarla
SET @col_exists = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'diet_menu_recipes' 
    AND COLUMN_NAME = 'meal_id');

SET @sql = IF(@col_exists = 0,
    'ALTER TABLE diet_menu_recipes ADD COLUMN meal_id BIGINT NULL',
    'SELECT "Column meal_id already exists" AS message');

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Agregar foreign key si la columna existe y no tiene la constraint
SET @fk_exists = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'diet_menu_recipes' 
    AND CONSTRAINT_NAME = 'diet_menu_recipes_ibfk_meal_id');

SET @sql2 = IF(@fk_exists = 0 AND @col_exists = 0,
    'ALTER TABLE diet_menu_recipes ADD FOREIGN KEY (meal_id) REFERENCES diet_meals(id) ON DELETE CASCADE',
    'SELECT "Foreign key already exists or column does not exist" AS message');

PREPARE stmt2 FROM @sql2;
EXECUTE stmt2;
DEALLOCATE PREPARE stmt2;

-- Agregar columna observaciones a diet_menus si no existe
SET @col_exists2 = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'diet_menus' 
    AND COLUMN_NAME = 'observaciones');

SET @sql3 = IF(@col_exists2 = 0,
    'ALTER TABLE diet_menus ADD COLUMN observaciones TEXT',
    'SELECT "Column observaciones already exists" AS message');

PREPARE stmt3 FROM @sql3;
EXECUTE stmt3;
DEALLOCATE PREPARE stmt3;

-- Agregar columnas de objetivos nutricionales a diets si no existen
SET @col_exists3 = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'diets' 
    AND COLUMN_NAME = 'observaciones');

SET @sql4 = IF(@col_exists3 = 0,
    'ALTER TABLE diets ADD COLUMN observaciones TEXT',
    'SELECT "Column observaciones already exists" AS message');

PREPARE stmt4 FROM @sql4;
EXECUTE stmt4;
DEALLOCATE PREPARE stmt4;

SET @col_exists4 = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'diets' 
    AND COLUMN_NAME = 'total_kcal');

SET @sql5 = IF(@col_exists4 = 0,
    'ALTER TABLE diets ADD COLUMN total_kcal INT DEFAULT 2200',
    'SELECT "Column total_kcal already exists" AS message');

PREPARE stmt5 FROM @sql5;
EXECUTE stmt5;
DEALLOCATE PREPARE stmt5;

SET @col_exists5 = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'diets' 
    AND COLUMN_NAME = 'total_protein');

SET @sql6 = IF(@col_exists5 = 0,
    'ALTER TABLE diets ADD COLUMN total_protein INT DEFAULT 165',
    'SELECT "Column total_protein already exists" AS message');

PREPARE stmt6 FROM @sql6;
EXECUTE stmt6;
DEALLOCATE PREPARE stmt6;

SET @col_exists6 = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'diets' 
    AND COLUMN_NAME = 'total_carbs');

SET @sql7 = IF(@col_exists6 = 0,
    'ALTER TABLE diets ADD COLUMN total_carbs INT DEFAULT 220',
    'SELECT "Column total_carbs already exists" AS message');

PREPARE stmt7 FROM @sql7;
EXECUTE stmt7;
DEALLOCATE PREPARE stmt7;

SET @col_exists7 = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'diets' 
    AND COLUMN_NAME = 'total_fat');

SET @sql8 = IF(@col_exists7 = 0,
    'ALTER TABLE diets ADD COLUMN total_fat INT DEFAULT 73',
    'SELECT "Column total_fat already exists" AS message');

PREPARE stmt8 FROM @sql8;
EXECUTE stmt8;
DEALLOCATE PREPARE stmt8;
