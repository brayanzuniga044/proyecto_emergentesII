# Preparar SIGFAR en Render

SIGFAR ya incluye un application factory Flask (`app.create_app`), Flask-Migrate y las carpetas convencionales `app/templates` y `app/static`. La configuración de Render conserva esas rutas y usa Gunicorn para servir `run:app`.

## Antes de publicar

1. Confirma que el proyecto esté en el repositorio GitHub correcto y que `.env`, respaldos y volcados SQL no estén versionados. Este entorno de trabajo no contiene la carpeta `.git`, así que los cambios preparados aquí todavía no se pueden enviar al remoto.
2. Si la instalación actual contiene datos en MySQL/XAMPP, genera y verifica un respaldo completo antes de migrar. No apuntes una base con datos a `flask db upgrade` hasta confirmar que es la base correcta y que existe un respaldo restaurable.
3. SIGFAR usa modelos con nombres y tipos que deben cotejarse con el esquema MySQL real. El proyecto incluye migraciones para una instalación nueva, pero no una conversión automática de datos MySQL a PostgreSQL. No ejecutes una importación a ciegas. Primero compara tablas, columnas, conteos y claves; haz un ensayo de importación en una base PostgreSQL vacía y conserva la base MySQL original.

## Base de datos recomendada

Para una instalación de prueba, Render Postgres gratis funciona con `DATABASE_URL`, pero Render indica que vence a los 30 días; tras otros 14 días de gracia, elimina la base y sus datos. No uses ese plan para datos reales de farmacia. Para uso persistente, crea Postgres con almacenamiento persistente y respaldos, ya sea administrado por Render en un plan pagado o en otro proveedor confiable. Los servicios deben conectarse usando la URL interna si están en la misma región.

La aplicación acepta las URLs `postgres://` y `postgresql://` de Render y las convierte al driver `psycopg` instalado por `requirements.txt`. También conserva soporte local MySQL mediante las variables `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` y `DB_NAME`.

## Conectar GitHub y crear el servicio

1. Sube los cambios revisados a tu repositorio GitHub y abre Render.
2. Selecciona **New → Blueprint** y conecta el repositorio `brayanzuniga044/proyecto_emergentesII`. Render leerá `render.yaml` y preparará el servicio web `sigfar`.
3. Crea o selecciona una base PostgreSQL persistente. No selecciones el Postgres gratuito para registros reales.
4. En el servicio `sigfar`, agrega `DATABASE_URL` con la URL de conexión de la base (idealmente la URL interna de Render). Configura `APP_ENV=production`; `SECRET_KEY` se genera en el Blueprint. No pongas credenciales en el repositorio.
5. Usa estos comandos si Render los solicita:
   - Build: `pip install -r requirements.txt`
   - Start: `gunicorn run:app --bind 0.0.0.0:$PORT`
6. Antes de iniciar la aplicación, aplica las migraciones a la base vacía con `flask --app run.py db upgrade`. En el Shell del servicio puede ejecutarse `flask --app run.py init-db` una vez para cargar los roles estándar; este comando no borra tablas ni registros.
7. Crea el administrador con `flask --app run.py create-admin --email tu-correo@dominio.com`. El comando solicita la contraseña sin mostrarla. No existe una contraseña administrativa predeterminada.

El plan gratuito de la aplicación puede suspenderse cuando no recibe tráfico y no conserva archivos locales. Los datos de SIGFAR deben residir en PostgreSQL, no en SQLite ni en archivos de la instancia web.

## Variables de entorno

- `APP_ENV`: `production`.
- `SECRET_KEY`: cadena secreta única; Render la genera desde `render.yaml`.
- `DATABASE_URL`: URL PostgreSQL proporcionada por la base.
- `PORT`: la define Render; Gunicorn la utiliza en el comando de inicio.

No configures `DB_HOST=localhost` en producción. No copies el `.env` local a GitHub.

## Verificación después del despliegue

- Abre la URL `https://<servicio>.onrender.com/` y confirma que carga la página pública.
- Revisa en las herramientas del navegador que `/static/css/landing.css`, `/static/css/sigfar.css`, `/static/js/app.js` y las imágenes respondan correctamente.
- Entra a `/auth/login`, inicia sesión con el administrador creado y comprueba el panel, los módulos y reportes.
- Revisa los logs de Render si una ruta devuelve error. Confirma también que los datos de prueba aparezcan y que los conteos coincidan con el respaldo validado antes de aceptar la migración.

## Respaldo y migración de MySQL

El cambio del driver no copia registros entre motores. Antes de pasar de MySQL a PostgreSQL, exporta un respaldo de MySQL y guarda otra copia fuera del equipo; restaura ese respaldo en una instancia temporal y valida su contenido. Para la conversión usa una herramienta de migración MySQL→PostgreSQL o exportación/importación revisada, con todas las tablas y relaciones. Revisa especialmente tipos booleanos, fechas, decimales, valores de claves primarias y secuencias. Verifica conteos por tabla, claves foráneas, usuarios y hashes de contraseña antes de cambiar el tráfico. Mantén MySQL sin cambios hasta completar esa verificación.
