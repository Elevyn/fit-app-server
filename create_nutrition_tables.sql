-- Tablas para el sistema de Nutrición
-- Base de datos: fit_app (ajustar según tu base de datos)

-- ============================================
-- TABLAS DE ALIMENTOS
-- ============================================

-- Tabla principal de alimentos
CREATE TABLE IF NOT EXISTS foods (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    nombre VARCHAR(255) NOT NULL,
    tipo VARCHAR(100) NOT NULL,
    calorias DECIMAL(10, 2),
    protein DECIMAL(10, 2),
    carbs DECIMAL(10, 2),
    fat DECIMAL(10, 2),
    unidad VARCHAR(10) DEFAULT 'g',
    foto_url VARCHAR(500),
    foto_file_name VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    INDEX idx_user_id (user_id),
    INDEX idx_tipo (tipo),
    INDEX idx_deleted_at (deleted_at),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de alérgenos de alimentos (relación muchos a muchos)
CREATE TABLE IF NOT EXISTS food_allergens (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    food_id BIGINT NOT NULL,
    allergen_id INT NOT NULL,
    allergen_name VARCHAR(100) NOT NULL,
    allergen_color VARCHAR(7),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
    INDEX idx_food_id (food_id),
    INDEX idx_allergen_id (allergen_id),
    UNIQUE KEY unique_food_allergen (food_id, allergen_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de advertencias nutricionales de alimentos (relación muchos a muchos)
CREATE TABLE IF NOT EXISTS food_warnings (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    food_id BIGINT NOT NULL,
    warning_text VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
    INDEX idx_food_id (food_id),
    INDEX idx_warning_text (warning_text)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de porciones de alimentos
CREATE TABLE IF NOT EXISTS food_portions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    food_id BIGINT NOT NULL,
    tipo_porcion VARCHAR(100) NOT NULL,
    equivalencia DECIMAL(10, 2) NOT NULL COMMENT 'Equivalencia en gramos',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
    INDEX idx_food_id (food_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de enlaces a tiendas de alimentos
CREATE TABLE IF NOT EXISTS food_store_links (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    food_id BIGINT NOT NULL,
    link_url VARCHAR(1000) NOT NULL,
    link_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
    INDEX idx_food_id (food_id),
    INDEX idx_link_order (food_id, link_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- TABLAS DE RECETAS
-- ============================================

-- Tabla principal de recetas
CREATE TABLE IF NOT EXISTS recipes (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    nombre VARCHAR(255) NOT NULL,
    tipo VARCHAR(100) NOT NULL,
    preparacion VARCHAR(50) COMMENT 'INSTANT, FÁCIL, MEDIO, ELABORADO',
    tiempo_estimado VARCHAR(50) COMMENT '< 5 MIN, < 10 MIN, etc.',
    grupo VARCHAR(255),
    foto_url VARCHAR(500),
    foto_file_name VARCHAR(255),
    video_url VARCHAR(1000),
    video_file VARCHAR(500),
    video_file_name VARCHAR(255),
    video_source VARCHAR(20) COMMENT 'upload o youtube',
    is_favorite TINYINT(1) DEFAULT 0 COMMENT '1 si es favorita, 0 si no',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    INDEX idx_user_id (user_id),
    INDEX idx_tipo (tipo),
    INDEX idx_preparacion (preparacion),
    INDEX idx_deleted_at (deleted_at),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de utensilios de recetas (relación muchos a muchos)
CREATE TABLE IF NOT EXISTS recipe_utensils (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    recipe_id BIGINT NOT NULL,
    utensil_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    INDEX idx_recipe_id (recipe_id),
    INDEX idx_utensil_name (utensil_name),
    UNIQUE KEY unique_recipe_utensil (recipe_id, utensil_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de ingredientes de recetas
CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    recipe_id BIGINT NOT NULL,
    food_id BIGINT NULL COMMENT 'ID del alimento si existe en la base de datos',
    ingredient_name VARCHAR(255) NOT NULL COMMENT 'Nombre del ingrediente',
    cantidad DECIMAL(10, 2),
    medicion VARCHAR(50) COMMENT 'g, ml, unidades, etc.',
    ingredient_order INT DEFAULT 0,
    is_separator BOOLEAN DEFAULT FALSE COMMENT 'Si es un separador visual',
    is_recipe BOOLEAN DEFAULT FALSE COMMENT 'Si es otra receta incluida',
    linked_recipe_id BIGINT NULL COMMENT 'ID de la receta si is_recipe es true',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE SET NULL,
    FOREIGN KEY (linked_recipe_id) REFERENCES recipes(id) ON DELETE SET NULL,
    INDEX idx_recipe_id (recipe_id),
    INDEX idx_food_id (food_id),
    INDEX idx_ingredient_order (recipe_id, ingredient_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de pasos de preparación de recetas
CREATE TABLE IF NOT EXISTS recipe_steps (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    recipe_id BIGINT NOT NULL,
    step_number INT NOT NULL,
    step_text TEXT NOT NULL,
    step_type VARCHAR(20) DEFAULT 'STEP' COMMENT 'STEP o TIP',
    step_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    INDEX idx_recipe_id (recipe_id),
    INDEX idx_step_order (recipe_id, step_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- TABLAS DE DIETAS
-- ============================================

-- Tabla principal de dietas
CREATE TABLE IF NOT EXISTS diets (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    nombre VARCHAR(255) NOT NULL,
    tipo VARCHAR(50) NOT NULL COMMENT 'NORMAL, FLEXITARIANA, VEGETARIANA, VEGANA, PALEO, OTRO',
    safe_mode BOOLEAN DEFAULT FALSE COMMENT 'Modo seguro activado',
    grupo VARCHAR(255),
    foto_url VARCHAR(500),
    foto_file_name VARCHAR(255),
    trailer_url VARCHAR(1000),
    trailer_file VARCHAR(500),
    trailer_file_name VARCHAR(255),
    trailer_source VARCHAR(20) COMMENT 'upload o youtube',
    descripcion TEXT COMMENT 'Descripción para la tienda',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    INDEX idx_user_id (user_id),
    INDEX idx_tipo (tipo),
    INDEX idx_deleted_at (deleted_at),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de alérgenos de dietas (relación muchos a muchos) - solo si safe_mode está activado
CREATE TABLE IF NOT EXISTS diet_allergens (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    diet_id BIGINT NOT NULL,
    allergen_id INT NOT NULL,
    allergen_name VARCHAR(100) NOT NULL,
    allergen_color VARCHAR(7),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (diet_id) REFERENCES diets(id) ON DELETE CASCADE,
    INDEX idx_diet_id (diet_id),
    INDEX idx_allergen_id (allergen_id),
    UNIQUE KEY unique_diet_allergen (diet_id, allergen_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de advertencias nutricionales de dietas (relación muchos a muchos) - solo si safe_mode está activado
CREATE TABLE IF NOT EXISTS diet_warnings (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    diet_id BIGINT NOT NULL,
    warning_text VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (diet_id) REFERENCES diets(id) ON DELETE CASCADE,
    INDEX idx_diet_id (diet_id),
    INDEX idx_warning_text (warning_text)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de menús de dietas
CREATE TABLE IF NOT EXISTS diet_menus (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    diet_id BIGINT NOT NULL,
    menu_number INT NOT NULL COMMENT 'Número del menú (1, 2, 3, etc.)',
    menu_name VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (diet_id) REFERENCES diets(id) ON DELETE CASCADE,
    INDEX idx_diet_id (diet_id),
    INDEX idx_menu_number (diet_id, menu_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de recetas incluidas en menús de dietas
CREATE TABLE IF NOT EXISTS diet_menu_recipes (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    menu_id BIGINT NOT NULL,
    recipe_id BIGINT NOT NULL,
    meal_type VARCHAR(50) COMMENT 'DESAYUNO, COMIDA, CENA, SNACK, etc.',
    meal_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (menu_id) REFERENCES diet_menus(id) ON DELETE CASCADE,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    INDEX idx_menu_id (menu_id),
    INDEX idx_recipe_id (recipe_id),
    INDEX idx_meal_order (menu_id, meal_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- TABLAS ADICIONALES PARA RELACIONES
-- ============================================

-- Tabla de favoritos de recetas (usuarios que marcan recetas como favoritas)
CREATE TABLE IF NOT EXISTS recipe_favorites (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    recipe_id BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_recipe_id (recipe_id),
    UNIQUE KEY unique_user_recipe_favorite (user_id, recipe_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de grupos de recetas (carpetas personalizadas)
CREATE TABLE IF NOT EXISTS recipe_groups (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    group_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    INDEX idx_user_id (user_id),
    INDEX idx_deleted_at (deleted_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de recetas en grupos
CREATE TABLE IF NOT EXISTS recipe_group_items (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    group_id BIGINT NOT NULL,
    recipe_id BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (group_id) REFERENCES recipe_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    INDEX idx_group_id (group_id),
    INDEX idx_recipe_id (recipe_id),
    UNIQUE KEY unique_group_recipe (group_id, recipe_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- PROCEDIMIENTOS ALMACENADOS PARA SOFT DELETE
-- ============================================

-- Procedimiento para eliminar un alimento (soft delete)
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS soft_delete_food(IN food_id_param BIGINT)
BEGIN
    UPDATE foods 
    SET deleted_at = CURRENT_TIMESTAMP 
    WHERE id = food_id_param AND deleted_at IS NULL;
END//
DELIMITER ;

-- Procedimiento para eliminar una receta (soft delete)
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS soft_delete_recipe(IN recipe_id_param BIGINT)
BEGIN
    UPDATE recipes 
    SET deleted_at = CURRENT_TIMESTAMP 
    WHERE id = recipe_id_param AND deleted_at IS NULL;
END//
DELIMITER ;

-- Procedimiento para eliminar una dieta (soft delete)
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS soft_delete_diet(IN diet_id_param BIGINT)
BEGIN
    UPDATE diets 
    SET deleted_at = CURRENT_TIMESTAMP 
    WHERE id = diet_id_param AND deleted_at IS NULL;
END//
DELIMITER ;

-- Procedimiento para restaurar un alimento (undo soft delete)
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS restore_food(IN food_id_param BIGINT)
BEGIN
    UPDATE foods 
    SET deleted_at = NULL 
    WHERE id = food_id_param AND deleted_at IS NOT NULL;
END//
DELIMITER ;

-- Procedimiento para restaurar una receta (undo soft delete)
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS restore_recipe(IN recipe_id_param BIGINT)
BEGIN
    UPDATE recipes 
    SET deleted_at = NULL 
    WHERE id = recipe_id_param AND deleted_at IS NOT NULL;
END//
DELIMITER ;

-- Procedimiento para restaurar una dieta (undo soft delete)
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS restore_diet(IN diet_id_param BIGINT)
BEGIN
    UPDATE diets 
    SET deleted_at = NULL 
    WHERE id = diet_id_param AND deleted_at IS NOT NULL;
END//
DELIMITER ;

-- ============================================
-- VISTAS ÚTILES
-- ============================================

-- Vista de alimentos activos (no eliminados)
CREATE OR REPLACE VIEW v_active_foods AS
SELECT 
    f.*,
    COUNT(DISTINCT fa.id) as allergens_count,
    COUNT(DISTINCT fw.id) as warnings_count,
    COUNT(DISTINCT fp.id) as portions_count
FROM foods f
LEFT JOIN food_allergens fa ON f.id = fa.food_id
LEFT JOIN food_warnings fw ON f.id = fw.food_id
LEFT JOIN food_portions fp ON f.id = fp.food_id
WHERE f.deleted_at IS NULL
GROUP BY f.id;

-- Vista de recetas activas (no eliminadas)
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

-- Vista de dietas activas (no eliminadas)
CREATE OR REPLACE VIEW v_active_diets AS
SELECT 
    d.*,
    COUNT(DISTINCT dm.id) as menus_count,
    COUNT(DISTINCT da.id) as allergens_count,
    COUNT(DISTINCT dw.id) as warnings_count
FROM diets d
LEFT JOIN diet_menus dm ON d.id = dm.diet_id
LEFT JOIN diet_allergens da ON d.id = da.diet_id
LEFT JOIN diet_warnings dw ON d.id = dw.diet_id
WHERE d.deleted_at IS NULL
GROUP BY d.id;
