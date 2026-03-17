// Script para crear las tablas de agentes de IA en MySQL
// Ejecutar con: node create_ai_agents_tables.js

require('dotenv').config();
const mysql = require('mysql2/promise');
const config = require('./config');
const fs = require('fs');
const path = require('path');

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

        // Leer el archivo SQL
        const sqlFile = path.join(__dirname, 'create_ai_agents_tables.sql');
        const sql = fs.readFileSync(sqlFile, 'utf8');

        // Dividir por sentencias SQL (separadas por ;)
        const statements = sql
            .split(';')
            .map(s => s.trim())
            .filter(s => s.length > 0 && !s.startsWith('--'));

        console.log(`\n📋 Ejecutando ${statements.length} sentencias SQL...`);

        for (let i = 0; i < statements.length; i++) {
            const statement = statements[i];
            if (statement.trim()) {
                try {
                    await connection.query(statement);
                    console.log(`✅ Sentencia ${i + 1} ejecutada correctamente`);
                } catch (error) {
                    if (error.code === 'ER_TABLE_EXISTS_ERROR' || error.code === 'ER_DUP_TABLE') {
                        console.log(`ℹ️  Tabla ya existe (sentencia ${i + 1})`);
                    } else if (error.code === 'ER_DUP_KEYNAME' || error.code === 'ER_DUP_CONSTRAINT_NAME') {
                        console.log(`ℹ️  Índice/FK ya existe (sentencia ${i + 1})`);
                    } else {
                        console.error(`❌ Error en sentencia ${i + 1}:`, error.message);
                        console.error('Sentencia:', statement.substring(0, 100) + '...');
                    }
                }
            }
        }

        // Verificar estructuras
        console.log('\n📊 Verificando tablas creadas...');
        const tables = ['ai_agents', 'ai_agent_conversations', 'ai_agent_messages', 'ai_agent_files'];
        
        for (const tableName of tables) {
            try {
                const [rows] = await connection.query(`DESCRIBE ${tableName}`);
                console.log(`\n✅ Tabla ${tableName}:`);
                console.table(rows);
            } catch (error) {
                console.error(`❌ Error al verificar tabla ${tableName}:`, error.message);
            }
        }

        console.log('\n✅ ¡Proceso completado!');
        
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


