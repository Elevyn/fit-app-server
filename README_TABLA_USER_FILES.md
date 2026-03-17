# Crear Tabla user_files en MySQL

Este documento explica cómo crear la tabla `user_files` en MySQL para almacenar los archivos subidos por los usuarios.

## Método 1: Usando phpMyAdmin (Recomendado)

1. Abre phpMyAdmin en tu navegador:
   ```
   http://localhost/phpmyadmin
   ```

2. Selecciona tu base de datos (probablemente `fitness` o `thepulse_db`)

3. Ve a la pestaña **"SQL"** en la parte superior

4. Abre el archivo `create_user_files_table.sql` y copia todo su contenido

5. Pega el contenido en el área de texto de SQL

6. Haz clic en **"Continuar"** o **"Ejecutar"**

7. Deberías ver un mensaje de éxito confirmando que la tabla se creó

## Método 2: Desde la línea de comandos

Si prefieres usar la terminal:

```bash
# Navega a la carpeta del servidor
cd "/Applications/XAMPP/xamppfiles/htdocs/Fit APP/server"

# Ejecuta el script SQL (reemplaza 'fitness' con el nombre de tu base de datos)
mysql -u root -p fitness < create_user_files_table.sql
```

Te pedirá la contraseña de MySQL (probablemente esté vacía si usas XAMPP con configuración por defecto).

## Método 3: El código lo crea automáticamente

El código del servidor Node.js está configurado para crear la tabla automáticamente cuando:
- Un usuario sube un archivo por primera vez
- Un usuario intenta ver sus archivos por primera vez

Sin embargo, si prefieres crearla manualmente antes, usa uno de los métodos anteriores.

## Verificar que la tabla existe

En phpMyAdmin:
1. Selecciona tu base de datos
2. Busca la tabla `user_files` en la lista de tablas
3. Haz clic en ella para ver su estructura

O ejecuta esta consulta SQL:
```sql
SHOW TABLES LIKE 'user_files';
```

## Estructura de la tabla

La tabla `user_files` tiene las siguientes columnas:

- `id`: ID único del archivo (auto-incremental)
- `user_id`: ID del usuario propietario (relacionado con `users.id_usuario`)
- `file_name`: Nombre original del archivo
- `file_type`: Tipo de archivo (image, video, pdf, document)
- `file_size`: Tamaño del archivo en bytes
- `file_url`: URL relativa del archivo (ej: `/uploads/user-files/1234567890-foto.jpg`)
- `file_path`: Ruta completa del archivo en el servidor
- `uploaded_at`: Fecha y hora de subida (timestamp automático)

## Solución de problemas

### Error: "Table already exists"
- La tabla ya existe, no necesitas crearla de nuevo
- Si quieres recrearla, primero elimínala: `DROP TABLE user_files;`

### Error: "Foreign key constraint fails"
- Verifica que la tabla `users` existe y tiene la columna `id_usuario`
- Si la tabla `users` tiene un nombre diferente, ajusta el script SQL

### Error: "Access denied"
- Verifica que tienes permisos de administrador en MySQL
- En XAMPP, el usuario por defecto es `root` sin contraseña




