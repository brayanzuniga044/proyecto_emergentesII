# SIGFAR – Sistema de Gestión Farmacéutica

Aplicación Flask para gestionar usuarios, roles, medicamentos, compras, lotes, ventas, inventario, recetas, clientes, proveedores y reportes.

## Tecnologías y base de datos

Python, Flask, Flask-SQLAlchemy, Flask-Migrate/Alembic, Flask-Login, Flask-WTF, SQLAlchemy y PostgreSQL en producción. El desarrollo local usa SQLite si DATABASE_URL no está configurada. El proyecto no requiere MySQL ni XAMPP.

## Ejecución local en Windows

1. Instala Python 3.12.
2. Desde la raíz del repositorio crea y activa un entorno virtual:

    py -m venv .venv
    .venv\Scripts\Activate.ps1

3. Instala las dependencias:

    pip install -r requirements.txt

4. Copia .env.example a .env y configura una SECRET_KEY local distinta. No subas .env a GitHub.
5. Crea el esquema local y los roles:

    flask --app run.py db upgrade
    flask --app run.py init-db

6. Crea el primer administrador. La contraseña se solicita de forma oculta:

    flask --app run.py create-admin --email admin@tu-dominio.local

7. Inicia la aplicación:

    flask --app run.py run --debug

Abre http://127.0.0.1:5000. La base SQLite local queda en instance/sigfar-dev.sqlite y está excluida de Git.

## Despliegue en Render

Consulta [DEPLOY_RENDER.md](DEPLOY_RENDER.md) para crear una base PostgreSQL nueva, configurar las variables de entorno, aplicar Alembic y crear el primer administrador. No ejecutes esas instrucciones contra otra base.

## Cuenta administrativa

No se crea una contraseña predeterminada. El comando create-admin usa Werkzeug para guardar un hash de contraseña, evita duplicar el correo y requiere que init-db haya creado primero los roles.

## Esquema

Las migraciones Alembic crean 18 tablas: las 17 tablas operativas y contactos. Para un esquema vacío, ejecuta flask --app run.py db upgrade. Después ejecuta flask --app run.py init-db para insertar los roles estándar.

## Pruebas

Las pruebas de tests/ usan SQLite aislado y no se conectan a la base local ni a Render. Ejecuta pytest desde el entorno virtual.

## Estructura

app/__init__.py crea la aplicación; app/models.py define el modelo relacional; app/auth.py gestiona las sesiones; app/routes.py contiene las rutas; app/templates/ y app/static/ guardan la interfaz. config.py, migrations/, render.yaml y DEPLOY_RENDER.md contienen configuración y migraciones.
