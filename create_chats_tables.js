require('dotenv').config();
const mysql = require('mysql2/promise');
const fs = require('fs');
const config = require('./config');

async function createTables() {
    let connection;
    try {
        // Crear conexión a la base de datos
        connection = await mysql.createConnection({
            host: config.DB_HOST,
            user: config.DB_USER,
            password: config.DB_PASSWORD,
            database: config.DB_DATABASE,
            multipleStatements: true
        });

        console.log('✅ Conectado a la base de datos');

        // Leer el archivo SQL
        const sql = fs.readFileSync('./create_chats_tables.sql', 'utf8');

        // Ejecutar las consultas
        await connection.query(sql);

        console.log('✅ Tablas de chats creadas exitosamente');
        console.log('   - broadcast_chats');
        console.log('   - broadcast_chat_members');
        console.log('   - broadcast_chat_messages');

    } catch (error) {
        console.error('❌ Error al crear las tablas:', error.message);
        process.exit(1);
    } finally {
        if (connection) {
            await connection.end();
        }
    }
}

createTables();



