/**
 * Script para identificar y eliminar tablas no utilizadas de la base de datos
 * 
 * IMPORTANTE: Este script solo LISTA las tablas no utilizadas.
 * Para eliminar, debes descomentar la línea correspondiente.
 */

require('dotenv').config();
const mysql = require('mysql2/promise');
const config = require('./config');

// Tablas que SÍ se usan en el código (basado en análisis del código fuente)
const USED_TABLES = [
    'users',
    'encuestas',
    'preguntas',
    'respuestas',
    'verification_codes',
    'password_resets',
    'discount_codes',
    'user_survey_permissions'
];

async function analyzeTables() {
    let connection;
    
    try {
        // Conectar a la base de datos
        connection = await mysql.createConnection({
            host: config.DB_HOST,
            user: config.DB_USER,
            password: config.DB_PASSWORD,
            database: config.DB_DATABASE
        });

        console.log('✅ Conectado a la base de datos:', config.DB_DATABASE);
        console.log('\n📋 Analizando tablas...\n');

        // Obtener todas las tablas
        const [tables] = await connection.execute('SHOW TABLES');
        const tableNames = tables.map(row => Object.values(row)[0]);

        console.log('📊 Total de tablas encontradas:', tableNames.length);
        console.log('\n✅ Tablas que SÍ se usan:');
        USED_TABLES.forEach(table => {
            if (tableNames.includes(table)) {
                console.log(`   ✓ ${table}`);
            } else {
                console.log(`   ⚠ ${table} (NO EXISTE en la BD)`);
            }
        });

        // Identificar tablas no utilizadas
        const unusedTables = tableNames.filter(table => !USED_TABLES.includes(table));

        if (unusedTables.length === 0) {
            console.log('\n✨ ¡Excelente! No hay tablas no utilizadas.');
        } else {
            console.log('\n❌ Tablas NO utilizadas encontradas:');
            console.log('   (Estas tablas pueden ser eliminadas)\n');

            for (const table of unusedTables) {
                try {
                    // Contar registros
                    const [rows] = await connection.execute(`SELECT COUNT(*) as count FROM ${table}`);
                    const count = rows[0].count;
                    
                    console.log(`   📦 ${table}`);
                    console.log(`      Registros: ${count}`);
                    console.log(`      Comando para eliminar: DROP TABLE IF EXISTS ${table};`);
                    console.log('');
                } catch (err) {
                    console.log(`   ⚠ ${table} - Error al leer: ${err.message}`);
                }
            }

            console.log('\n⚠️  IMPORTANTE:');
            console.log('   1. Revisa cada tabla antes de eliminarla');
            console.log('   2. Crea un backup: mysqldump -u root -p fitness > backup.sql');
            console.log('   3. Ejecuta los comandos DROP TABLE manualmente o descomenta las líneas abajo');
        }

        // Generar script SQL para eliminar
        if (unusedTables.length > 0) {
            console.log('\n📝 Script SQL generado:');
            console.log('USE fitness;');
            console.log('');
            unusedTables.forEach(table => {
                console.log(`-- DROP TABLE IF EXISTS ${table};`);
            });
        }

    } catch (error) {
        console.error('❌ Error:', error.message);
    } finally {
        if (connection) {
            await connection.end();
        }
    }
}

// Ejecutar análisis
analyzeTables();












