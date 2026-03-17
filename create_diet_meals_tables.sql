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
ALTER TABLE diet_menu_recipes 
ADD COLUMN IF NOT EXISTS meal_id BIGINT NULL,
ADD FOREIGN KEY IF NOT EXISTS (meal_id) REFERENCES diet_meals(id) ON DELETE CASCADE;

-- Agregar columna observaciones a diet_menus si no existe
ALTER TABLE diet_menus 
ADD COLUMN IF NOT EXISTS observaciones TEXT;

-- Agregar columnas de objetivos nutricionales a diets si no existen
ALTER TABLE diets 
ADD COLUMN IF NOT EXISTS observaciones TEXT,
ADD COLUMN IF NOT EXISTS total_kcal INT DEFAULT 2200,
ADD COLUMN IF NOT EXISTS total_protein INT DEFAULT 165,
ADD COLUMN IF NOT EXISTS total_carbs INT DEFAULT 220,
ADD COLUMN IF NOT EXISTS total_fat INT DEFAULT 73;
