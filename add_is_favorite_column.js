const mysql = require('mysql2/promise');
const config = require('./config');

async function addIsFavoriteColumn() {
    let connection;
    try {
        // Crear conexión
        connection = await mysql.createConnection({
            host: config.DB_HOST,
            user: config.DB_USER,
            password: config.DB_PASSWORD,
            database: config.DB_DATABASE
        });

        console.log('Conectado a la base de datos:', config.DB_DATABASE);

        // Verificar si la columna ya existe
        const [columns] = await connection.execute(
            `SELECT COLUMN_NAME 
             FROM INFORMATION_SCHEMA.COLUMNS 
             WHERE TABLE_SCHEMA = ? 
             AND TABLE_NAME = 'recipes' 
             AND COLUMN_NAME = 'is_favorite'`,
            [config.DB_DATABASE]
        );

        if (columns.length > 0) {
            console.log('✓ La columna is_favorite ya existe en la tabla recipes');
        } else {
            // Agregar la columna
            await connection.execute(
                `ALTER TABLE recipes 
                 ADD COLUMN is_favorite TINYINT(1) DEFAULT 0 COMMENT '1 si es favorita, 0 si no' 
                 AFTER video_source`
            );
            console.log('✓ Columna is_favorite agregada exitosamente');
        }

        // Actualizar la vista
        await connection.execute(`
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
            GROUP BY r.id
        `);
        console.log('✓ Vista v_active_recipes actualizada exitosamente');

        console.log('\n✅ Script ejecutado correctamente!');
        
    } catch (error) {
        console.error('❌ Error al ejecutar el script:');
        console.error('Mensaje:', error.message);
        console.error('Código:', error.code);
        console.error('Stack:', error.stack);
        if (error.code === 'ER_DUP_FIELDNAME') {
            console.log('ℹ️  La columna is_favorite ya existe');
        }
    } finally {
        if (connection) {
            await connection.end();
            console.log('Conexión cerrada');
        }
    }
}

// Ejecutar el script
addIsFavoriteColumn();
