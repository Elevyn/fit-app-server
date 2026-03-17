// Script para crear las tablas de contenidos y timeline en MySQL
// Ejecutar con: node create_content_tables.js

require('dotenv').config();
const mysql = require('mysql2/promise');
const config = require('./config');

async function createTables() {
    let connection;
    
    try {
        console.log('🔌 Conectando a MySQL...');
        connection = await mysql.createConnection({
            host: config.DB_HOST,
            user: config.DB_USER,
            password: config.DB_PASSWORD,
            database: config.DB_DATABASE
        });

        console.log('✅ Conectado a MySQL exitosamente');

        // Crear tabla de contenidos principales
        console.log('\n📋 Creando tabla contents...');
        await connection.query(`
            CREATE TABLE IF NOT EXISTS contents (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                name VARCHAR(255) NOT NULL,
                type VARCHAR(100) NOT NULL,
                theme_description TEXT,
                theme_image_url VARCHAR(500),
                trailer_video_url VARCHAR(500),
                trailer_youtube_link VARCHAR(500),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        `);
        console.log('✅ Tabla contents creada');

        // Crear tabla de timeline (contenidos dentro de un contenido)
        console.log('\n📋 Creando tabla content_timeline...');
        await connection.query(`
            CREATE TABLE IF NOT EXISTS content_timeline (
                id INT AUTO_INCREMENT PRIMARY KEY,
                content_id INT NOT NULL,
                user_id INT NOT NULL,
                content_type ENUM('text', 'image', 'document', 'link', 'video', 'audio') NOT NULL,
                title VARCHAR(255),
                description TEXT,
                cover_url VARCHAR(500),
                file_url VARCHAR(500),
                file_path VARCHAR(500),
                link_url VARCHAR(500),
                file_size BIGINT,
                display_order INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_content_id (content_id),
                INDEX idx_user_id (user_id),
                INDEX idx_display_order (display_order)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        `);
        console.log('✅ Tabla content_timeline creada');

        // Intentar agregar foreign keys
        console.log('\n🔗 Agregando foreign keys...');
        try {
            await connection.query(`
                ALTER TABLE contents 
                ADD CONSTRAINT fk_contents_user_id 
                FOREIGN KEY (user_id) REFERENCES users(id_usuario) ON DELETE CASCADE;
            `);
            console.log('✅ Foreign key para contents agregada');
        } catch (fkError) {
            if (fkError.code !== 'ER_DUP_KEYNAME' && fkError.code !== 'ER_DUP_CONSTRAINT_NAME') {
                console.log('⚠️  No se pudo agregar foreign key para contents:', fkError.message);
            } else {
                console.log('ℹ️  Foreign key para contents ya existe');
            }
        }

        try {
            await connection.query(`
                ALTER TABLE content_timeline 
                ADD CONSTRAINT fk_timeline_content_id 
                FOREIGN KEY (content_id) REFERENCES contents(id) ON DELETE CASCADE;
            `);
            console.log('✅ Foreign key para content_timeline (content_id) agregada');
        } catch (fkError) {
            if (fkError.code !== 'ER_DUP_KEYNAME' && fkError.code !== 'ER_DUP_CONSTRAINT_NAME') {
                console.log('⚠️  No se pudo agregar foreign key para content_timeline:', fkError.message);
            } else {
                console.log('ℹ️  Foreign key para content_timeline ya existe');
            }
        }

        try {
            await connection.query(`
                ALTER TABLE content_timeline 
                ADD CONSTRAINT fk_timeline_user_id 
                FOREIGN KEY (user_id) REFERENCES users(id_usuario) ON DELETE CASCADE;
            `);
            console.log('✅ Foreign key para content_timeline (user_id) agregada');
        } catch (fkError) {
            if (fkError.code !== 'ER_DUP_KEYNAME' && fkError.code !== 'ER_DUP_CONSTRAINT_NAME') {
                console.log('⚠️  No se pudo agregar foreign key para content_timeline user_id:', fkError.message);
            } else {
                console.log('ℹ️  Foreign key para content_timeline user_id ya existe');
            }
        }

        // Verificar estructuras
        console.log('\n📊 Estructura de la tabla contents:');
        const [contentsRows] = await connection.query('DESCRIBE contents');
        console.table(contentsRows);

        console.log('\n📊 Estructura de la tabla content_timeline:');
        const [timelineRows] = await connection.query('DESCRIBE content_timeline');
        console.table(timelineRows);

        console.log('\n✅ ¡Tablas creadas y verificadas exitosamente!');
        
    } catch (error) {
        console.error('❌ Error:', error.message);
        console.error('Detalles:', error);
        process.exit(1);
    } finally {
        if (connection) {
            await connection.end();
            console.log('\n🔌 Conexión cerrada');
        }
    }
}

createTables();




