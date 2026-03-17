require('dotenv').config();
const mysql = require('mysql2/promise');
const fs = require('fs');
const path = require('path');
const config = require('./config');

async function createFormsTables() {
  let connection;
  
  try {
    // Crear pool de conexiones (igual que en index.js)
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

    // Definir las tablas directamente en el código (más confiable que parsear SQL)
    const tables = [
      {
        name: 'forms',
        sql: `CREATE TABLE IF NOT EXISTS forms (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          title VARCHAR(255) NOT NULL,
          description TEXT,
          color VARCHAR(7) DEFAULT '#ff5a5f',
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          responses INT DEFAULT 0,
          completions INT DEFAULT 0,
          user_id BIGINT,
          is_active BOOLEAN DEFAULT TRUE,
          INDEX idx_user_id (user_id),
          INDEX idx_created_at (created_at),
          INDEX idx_updated_at (updated_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'form_tags',
        sql: `CREATE TABLE IF NOT EXISTS form_tags (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          form_id BIGINT NOT NULL,
          tag_name VARCHAR(100) NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE,
          INDEX idx_form_id (form_id),
          INDEX idx_tag_name (tag_name),
          UNIQUE KEY unique_form_tag (form_id, tag_name)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'form_questions',
        sql: `CREATE TABLE IF NOT EXISTS form_questions (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          form_id BIGINT NOT NULL,
          type VARCHAR(50) NOT NULL,
          title TEXT NOT NULL,
          description TEXT,
          required BOOLEAN DEFAULT FALSE,
          rating_scale INT,
          media_type VARCHAR(20) DEFAULT 'text',
          video_url TEXT,
          video_file VARCHAR(500),
          video_file_name VARCHAR(255),
          video_source VARCHAR(20),
          \`order\` INT NOT NULL DEFAULT 0,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE,
          INDEX idx_form_id (form_id),
          INDEX idx_order (form_id, \`order\`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'question_options',
        sql: `CREATE TABLE IF NOT EXISTS question_options (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          question_id BIGINT NOT NULL,
          option_text VARCHAR(500) NOT NULL,
          option_order INT NOT NULL DEFAULT 0,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
          INDEX idx_question_id (question_id),
          INDEX idx_option_order (question_id, option_order)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'question_images',
        sql: `CREATE TABLE IF NOT EXISTS question_images (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          question_id BIGINT NOT NULL,
          image_url VARCHAR(500) NOT NULL,
          image_order INT NOT NULL DEFAULT 0,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
          INDEX idx_question_id (question_id),
          INDEX idx_image_order (question_id, image_order)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'question_conditional_logic',
        sql: `CREATE TABLE IF NOT EXISTS question_conditional_logic (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          question_id BIGINT NOT NULL,
          condition_type VARCHAR(50) NOT NULL,
          condition_value VARCHAR(500),
          condition_option VARCHAR(500),
          target_question_id BIGINT NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
          FOREIGN KEY (target_question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
          INDEX idx_question_id (question_id),
          INDEX idx_target_question_id (target_question_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'form_responses',
        sql: `CREATE TABLE IF NOT EXISTS form_responses (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          form_id BIGINT NOT NULL,
          user_id BIGINT,
          session_id VARCHAR(255),
          ip_address VARCHAR(45),
          user_agent TEXT,
          started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          completed_at TIMESTAMP NULL,
          is_completed BOOLEAN DEFAULT FALSE,
          FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE,
          INDEX idx_form_id (form_id),
          INDEX idx_user_id (user_id),
          INDEX idx_session_id (session_id),
          INDEX idx_completed_at (completed_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'question_responses',
        sql: `CREATE TABLE IF NOT EXISTS question_responses (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          response_id BIGINT NOT NULL,
          question_id BIGINT NOT NULL,
          answer_text TEXT,
          answer_number DECIMAL(10, 2),
          answer_date DATE,
          answer_rating INT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (response_id) REFERENCES form_responses(id) ON DELETE CASCADE,
          FOREIGN KEY (question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
          INDEX idx_response_id (response_id),
          INDEX idx_question_id (question_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'response_selected_options',
        sql: `CREATE TABLE IF NOT EXISTS response_selected_options (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          question_response_id BIGINT NOT NULL,
          option_id BIGINT NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (question_response_id) REFERENCES question_responses(id) ON DELETE CASCADE,
          FOREIGN KEY (option_id) REFERENCES question_options(id) ON DELETE CASCADE,
          INDEX idx_question_response_id (question_response_id),
          INDEX idx_option_id (option_id),
          UNIQUE KEY unique_response_option (question_response_id, option_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
      },
      {
        name: 'response_selected_images',
        sql: `CREATE TABLE IF NOT EXISTS response_selected_images (
          id BIGINT PRIMARY KEY AUTO_INCREMENT,
          question_response_id BIGINT NOT NULL,
          image_id BIGINT NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY (question_response_id) REFERENCES question_responses(id) ON DELETE CASCADE,
          FOREIGN KEY (image_id) REFERENCES question_images(id) ON DELETE CASCADE,
          INDEX idx_question_response_id (question_response_id),
          INDEX idx_image_id (image_id),
          UNIQUE KEY unique_response_image (question_response_id, image_id)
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

    // Crear triggers (sin DELIMITER, usando ; directamente)
    console.log('\n📝 Creando triggers...\n');

    const triggers = [
      {
        name: 'update_form_responses_count',
        sql: `CREATE TRIGGER IF NOT EXISTS update_form_responses_count
          AFTER INSERT ON form_responses
          FOR EACH ROW
          BEGIN
            UPDATE forms 
            SET responses = responses + 1 
            WHERE id = NEW.form_id;
          END`
      },
      {
        name: 'update_form_completions_count',
        sql: `CREATE TRIGGER IF NOT EXISTS update_form_completions_count
          AFTER UPDATE ON form_responses
          FOR EACH ROW
          BEGIN
            IF NEW.is_completed = TRUE AND OLD.is_completed = FALSE THEN
              UPDATE forms 
              SET completions = completions + 1 
              WHERE id = NEW.form_id;
            END IF;
          END`
      }
    ];

    for (const trigger of triggers) {
      try {
        await connection.query(trigger.sql);
        console.log(`  ✅ Trigger creado: ${trigger.name}`);
      } catch (error) {
        if (error.code === 'ER_TRG_ALREADY_EXISTS' || error.message.includes('already exists')) {
          console.log(`  ⚠️  Trigger ya existe: ${trigger.name} (omitido)`);
        } else {
          console.error(`  ❌ Error creando trigger ${trigger.name}:`, error.message);
        }
      }
    }

    console.log('\n✅ Proceso completado. Verificando tablas creadas...\n');

    // Verificar que las tablas se crearon correctamente
    const [foundTables] = await connection.query(`
      SELECT TABLE_NAME 
      FROM information_schema.TABLES 
      WHERE TABLE_SCHEMA = ? 
      AND TABLE_NAME IN (
        'forms', 
        'form_tags', 
        'form_questions', 
        'question_options', 
        'question_images', 
        'question_conditional_logic',
        'form_responses',
        'question_responses',
        'response_selected_options',
        'response_selected_images'
      )
      ORDER BY TABLE_NAME
    `, [config.DB_DATABASE]);

    console.log('📊 Tablas encontradas en la base de datos:');
    foundTables.forEach(table => {
      console.log(`  ✓ ${table.TABLE_NAME}`);
    });

    if (foundTables.length === 0) {
      console.log('\n⚠️  No se encontraron tablas. Puede que haya ocurrido un error.');
    } else if (foundTables.length < 10) {
      console.log(`\n⚠️  Se esperaban 10 tablas pero se encontraron ${foundTables.length}.`);
    } else {
      console.log(`\n🎉 ¡Todas las tablas se crearon correctamente! (${foundTables.length}/10)`);
    }

  } catch (error) {
    console.error('❌ Error al crear las tablas:', error);
    process.exit(1);
  } finally {
    if (connection) {
      connection.release(); // Usar release() en lugar de end() para pool
      console.log('\n🔌 Conexión liberada.');
    }
  }
}

// Ejecutar el script
createFormsTables();

