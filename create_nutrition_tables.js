require('dotenv').config();
const mysql = require('mysql2/promise');
const config = require('./config');

async function createNutritionTables() {
  let connection;
  
  try {
    // Crear pool de conexiones
    const pool = mysql.createPool({
      host: config.DB_HOST,
      user: config.DB_USER,
      password: config.DB_PASSWORD,
      database: config.DB_DATABASE,
      waitForConnections: true,
      connectionLimit: 10,
      queueLimit: 0,
      multipleStatements: true
    });

    // Obtener una conexión del pool
    connection = await pool.getConnection();

    console.log('✅ Conectado a la base de datos:', config.DB_DATABASE);

    // Definir las tablas directamente en el código
    const tables = [
      {
        name: 'foods',
        sql: `CREATE TABLE IF NOT EXISTS foods (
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
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'food_allergens',
        sql: `CREATE TABLE IF NOT EXISTS food_allergens (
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
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'food_warnings',
        sql: `CREATE TABLE IF NOT EXISTS food_warnings (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          food_id BIGINT NOT NULL,
          warning_text VARCHAR(255) NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
          INDEX idx_food_id (food_id),
          INDEX idx_warning_text (warning_text)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'food_portions',
        sql: `CREATE TABLE IF NOT EXISTS food_portions (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          food_id BIGINT NOT NULL,
          tipo_porcion VARCHAR(100) NOT NULL,
          equivalencia DECIMAL(10, 2) NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
          INDEX idx_food_id (food_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'food_store_links',
        sql: `CREATE TABLE IF NOT EXISTS food_store_links (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          food_id BIGINT NOT NULL,
          link_url VARCHAR(1000) NOT NULL,
          link_order INT DEFAULT 0,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
          INDEX idx_food_id (food_id),
          INDEX idx_link_order (food_id, link_order)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'recipes',
        sql: `CREATE TABLE IF NOT EXISTS recipes (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          user_id BIGINT NOT NULL,
          nombre VARCHAR(255) NOT NULL,
          tipo VARCHAR(100) NOT NULL,
          preparacion VARCHAR(50),
          tiempo_estimado VARCHAR(50),
          grupo VARCHAR(255),
          foto_url VARCHAR(500),
          foto_file_name VARCHAR(255),
          video_url VARCHAR(1000),
          video_file VARCHAR(500),
          video_file_name VARCHAR(255),
          video_source VARCHAR(20),
          is_favorite TINYINT(1) DEFAULT 0 COMMENT '1 si es favorita, 0 si no',
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          deleted_at TIMESTAMP NULL,
          INDEX idx_user_id (user_id),
          INDEX idx_tipo (tipo),
          INDEX idx_preparacion (preparacion),
          INDEX idx_deleted_at (deleted_at),
          INDEX idx_created_at (created_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'recipe_utensils',
        sql: `CREATE TABLE IF NOT EXISTS recipe_utensils (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          recipe_id BIGINT NOT NULL,
          utensil_name VARCHAR(100) NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
          INDEX idx_recipe_id (recipe_id),
          INDEX idx_utensil_name (utensil_name),
          UNIQUE KEY unique_recipe_utensil (recipe_id, utensil_name)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'recipe_ingredients',
        sql: `CREATE TABLE IF NOT EXISTS recipe_ingredients (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          recipe_id BIGINT NOT NULL,
          food_id BIGINT NULL,
          ingredient_name VARCHAR(255) NOT NULL,
          cantidad DECIMAL(10, 2),
          medicion VARCHAR(50),
          ingredient_order INT DEFAULT 0,
          is_separator BOOLEAN DEFAULT FALSE,
          is_recipe BOOLEAN DEFAULT FALSE,
          linked_recipe_id BIGINT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
          FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE SET NULL,
          FOREIGN KEY (linked_recipe_id) REFERENCES recipes(id) ON DELETE SET NULL,
          INDEX idx_recipe_id (recipe_id),
          INDEX idx_food_id (food_id),
          INDEX idx_ingredient_order (recipe_id, ingredient_order)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'recipe_steps',
        sql: `CREATE TABLE IF NOT EXISTS recipe_steps (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          recipe_id BIGINT NOT NULL,
          step_number INT NOT NULL,
          step_text TEXT NOT NULL,
          step_type VARCHAR(20) DEFAULT 'STEP',
          step_order INT DEFAULT 0,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
          INDEX idx_recipe_id (recipe_id),
          INDEX idx_step_order (recipe_id, step_order)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'diets',
        sql: `CREATE TABLE IF NOT EXISTS diets (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          user_id BIGINT NOT NULL,
          nombre VARCHAR(255) NOT NULL,
          tipo VARCHAR(50) NOT NULL,
          safe_mode BOOLEAN DEFAULT FALSE,
          grupo VARCHAR(255),
          foto_url VARCHAR(500),
          foto_file_name VARCHAR(255),
          trailer_url VARCHAR(1000),
          trailer_file VARCHAR(500),
          trailer_file_name VARCHAR(255),
          trailer_source VARCHAR(20),
          descripcion TEXT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          deleted_at TIMESTAMP NULL,
          INDEX idx_user_id (user_id),
          INDEX idx_tipo (tipo),
          INDEX idx_deleted_at (deleted_at),
          INDEX idx_created_at (created_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'diet_allergens',
        sql: `CREATE TABLE IF NOT EXISTS diet_allergens (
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
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'diet_warnings',
        sql: `CREATE TABLE IF NOT EXISTS diet_warnings (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          diet_id BIGINT NOT NULL,
          warning_text VARCHAR(255) NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (diet_id) REFERENCES diets(id) ON DELETE CASCADE,
          INDEX idx_diet_id (diet_id),
          INDEX idx_warning_text (warning_text)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'diet_menus',
        sql: `CREATE TABLE IF NOT EXISTS diet_menus (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          diet_id BIGINT NOT NULL,
          menu_number INT NOT NULL,
          menu_name VARCHAR(255),
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          FOREIGN KEY (diet_id) REFERENCES diets(id) ON DELETE CASCADE,
          INDEX idx_diet_id (diet_id),
          INDEX idx_menu_number (diet_id, menu_number)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'diet_menu_recipes',
        sql: `CREATE TABLE IF NOT EXISTS diet_menu_recipes (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          menu_id BIGINT NOT NULL,
          recipe_id BIGINT NOT NULL,
          meal_type VARCHAR(50),
          meal_order INT DEFAULT 0,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (menu_id) REFERENCES diet_menus(id) ON DELETE CASCADE,
          FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
          INDEX idx_menu_id (menu_id),
          INDEX idx_recipe_id (recipe_id),
          INDEX idx_meal_order (menu_id, meal_order)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'recipe_favorites',
        sql: `CREATE TABLE IF NOT EXISTS recipe_favorites (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          user_id BIGINT NOT NULL,
          recipe_id BIGINT NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
          INDEX idx_user_id (user_id),
          INDEX idx_recipe_id (recipe_id),
          UNIQUE KEY unique_user_recipe_favorite (user_id, recipe_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'recipe_groups',
        sql: `CREATE TABLE IF NOT EXISTS recipe_groups (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          user_id BIGINT NOT NULL,
          group_name VARCHAR(255) NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          deleted_at TIMESTAMP NULL,
          INDEX idx_user_id (user_id),
          INDEX idx_deleted_at (deleted_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'recipe_group_items',
        sql: `CREATE TABLE IF NOT EXISTS recipe_group_items (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          group_id BIGINT NOT NULL,
          recipe_id BIGINT NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (group_id) REFERENCES recipe_groups(id) ON DELETE CASCADE,
          FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
          INDEX idx_group_id (group_id),
          INDEX idx_recipe_id (recipe_id),
          UNIQUE KEY unique_group_recipe (group_id, recipe_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      }
    ];

    console.log(`📝 Creando ${tables.length} tablas...\n`);

    // Crear cada tabla
    for (const table of tables) {
      try {
        await connection.query(table.sql);
        console.log(`  ✅ Tabla creada: ${table.name}`);
      } catch (error) {
        if (error.code === 'ER_TABLE_EXISTS_ERROR') {
          console.log(`  ⚠️  Tabla ya existe: ${table.name} (omitida)`);
        } else {
          console.error(`  ❌ Error creando tabla ${table.name}:`, error.message);
        }
      }
    }

    // Crear vistas
    console.log('\n📝 Creando vistas...\n');

    const views = [
      {
        name: 'v_active_foods',
        sql: `CREATE OR REPLACE VIEW v_active_foods AS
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
          GROUP BY f.id`
      },
      {
        name: 'v_active_recipes',
        sql: `CREATE OR REPLACE VIEW v_active_recipes AS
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
          GROUP BY r.id`
      },
      {
        name: 'v_active_diets',
        sql: `CREATE OR REPLACE VIEW v_active_diets AS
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
          GROUP BY d.id`
      }
    ];

    for (const view of views) {
      try {
        await connection.query(view.sql);
        console.log(`  ✅ Vista creada: ${view.name}`);
      } catch (error) {
        console.error(`  ❌ Error creando vista ${view.name}:`, error.message);
      }
    }

    console.log('\n✅ Proceso completado. Verificando tablas creadas...\n');

    // Verificar que las tablas principales se crearon correctamente
    const expectedTables = tables.map(t => t.name);

    const [foundTables] = await connection.query(`
      SELECT TABLE_NAME 
      FROM information_schema.TABLES 
      WHERE TABLE_SCHEMA = ? 
      AND TABLE_NAME IN (?)
      ORDER BY TABLE_NAME
    `, [config.DB_DATABASE, expectedTables]);

    console.log('📊 Tablas encontradas en la base de datos:');
    foundTables.forEach(table => {
      console.log(`  ✓ ${table.TABLE_NAME}`);
    });

    if (foundTables.length === 0) {
      console.log('\n⚠️  No se encontraron tablas. Puede que haya ocurrido un error.');
    } else if (foundTables.length < expectedTables.length) {
      console.log(`\n⚠️  Se esperaban ${expectedTables.length} tablas pero se encontraron ${foundTables.length}.`);
      const missing = expectedTables.filter(t => !foundTables.some(ft => ft.TABLE_NAME === t));
      console.log(`   Faltantes: ${missing.join(', ')}`);
    } else {
      console.log(`\n🎉 ¡Todas las tablas se crearon correctamente! (${foundTables.length}/${expectedTables.length})`);
    }

    // Verificar vistas
    const [foundViews] = await connection.query(`
      SELECT TABLE_NAME 
      FROM information_schema.VIEWS 
      WHERE TABLE_SCHEMA = ? 
      AND TABLE_NAME LIKE 'v_active_%'
      ORDER BY TABLE_NAME
    `, [config.DB_DATABASE]);

    if (foundViews.length > 0) {
      console.log('\n👁️  Vistas encontradas:');
      foundViews.forEach(view => {
        console.log(`  ✓ ${view.TABLE_NAME}`);
      });
    }

  } catch (error) {
    console.error('❌ Error al crear las tablas:', error);
    process.exit(1);
  } finally {
    if (connection) {
      connection.release();
      console.log('\n🔌 Conexión liberada.');
    }
  }
}

// Ejecutar el script
createNutritionTables();
