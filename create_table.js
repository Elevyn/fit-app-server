// Script para crear la tabla user_files en MySQL
// Ejecutar con: node create_table.js

require('dotenv').config();
const mysql = require('mysql2/promise');
const config = require('./config');

async function createTable() {
    let connection;
    
    try {
        console.log('🔌 Conectando a MySQL...');
        console.log('Base de datos:', config.DB_DATABASE);
        console.log('Host:', config.DB_HOST);
        console.log('Usuario:', config.DB_USER);
        
        connection = await mysql.createConnection({
            host: config.DB_HOST,
            user: config.DB_USER,
            password: config.DB_PASSWORD,
            database: config.DB_DATABASE
        });

        console.log('✅ Conectado a MySQL exitosamente');

        // Crear la tabla user_files
        console.log('\n📋 Creando tabla user_files...');
        
        await connection.query(`
            CREATE TABLE IF NOT EXISTS user_files (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                file_name VARCHAR(255) NOT NULL,
                file_type VARCHAR(50) NOT NULL,
                file_size BIGINT NOT NULL COMMENT 'Tamaño en bytes',
                file_url VARCHAR(500) NOT NULL COMMENT 'URL relativa del archivo',
                file_path VARCHAR(500) NOT NULL COMMENT 'Ruta completa del archivo en el servidor',
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        `);

        console.log('✅ Tabla user_files creada (o ya existía)');

        // Intentar agregar la foreign key
        console.log('\n🔗 Agregando foreign key...');
        try {
            await connection.query(`
                ALTER TABLE user_files 
                ADD CONSTRAINT fk_user_files_user_id 
                FOREIGN KEY (user_id) REFERENCES users(id_usuario) ON DELETE CASCADE;
            `);
            console.log('✅ Foreign key agregada exitosamente');
        } catch (fkError) {
            if (fkError.code === 'ER_DUP_KEYNAME' || fkError.code === 'ER_DUP_CONSTRAINT_NAME') {
                console.log('ℹ️  Foreign key ya existe, continuando...');
            } else {
                console.log('⚠️  No se pudo agregar foreign key:', fkError.message);
                console.log('   Esto puede ser normal si la tabla users no existe o tiene una estructura diferente');
            }
        }

        // Verificar la estructura de la tabla
        console.log('\n📊 Estructura de la tabla:');
        const [rows] = await connection.query('DESCRIBE user_files');
        console.table(rows);

        // Verificar si hay archivos
        const [fileCount] = await connection.query('SELECT COUNT(*) as count FROM user_files');
        console.log(`\n📁 Archivos en la tabla: ${fileCount[0].count}`);

        console.log('\n✅ ¡Tabla user_files creada y verificada exitosamente!');
        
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

// Ejecutar
createTable();




