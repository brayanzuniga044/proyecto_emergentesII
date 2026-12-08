# Farmacorp La Paz

Sistema Integral de Gestión y Administración de Farmacia para Farmacorp La Paz. Aplicación web monolítica para administrar catálogo, clientes, proveedores, compras, lotes, ventas, inventario, recetas y reportes, con interfaz en español y moneda boliviana.

## Tecnologías

Python 3.10+, Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF/CSRF, SQLAlchemy, MySQL 8 y PyMySQL. La interfaz utiliza Bootstrap 5, Bootstrap Icons, Chart.js y CSS adaptable.

## Instalación en Windows/XAMPP

Para mover el proyecto a otra computadora, exportar/importar la base y seguir el proceso paso a paso, consulta [MANUAL_INSTALACION_WINDOWS.md](MANUAL_INSTALACION_WINDOWS.md).

1. Instala Python 3.10 o superior y MySQL 8 (el MySQL incluido con XAMPP también funciona si su versión es compatible).
2. Crea la base de datos con `CREATE DATABASE farmacorp_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`.
3. En PowerShell, desde la raíz: `py -m venv .venv`, luego `.venv\Scripts\Activate.ps1`.
4. Instala requisitos: `pip install -r requirements.txt`.
5. Copia `.env.example` a `.env` y configura host, puerto, usuario, contraseña, clave secreta y nombre de base. No subas `.env` al repositorio.
6. Crea las tablas aplicando las migraciones incluidas: `flask --app run.py db upgrade`.
7. Carga los cuatro roles iniciales: `flask --app run.py init-db`.
8. Crea administrador con `flask --app run.py create-admin --email admin@tu-dominio.local`; la contraseña se solicita sin mostrarla.
9. Inicia con `flask --app run.py run --debug` y abre `http://127.0.0.1:5000`.

También se admite `DATABASE_URL=mysql+pymysql://usuario:clave@localhost:3306/farmacorp_db?charset=utf8mb4`.

## Cuenta administrativa

No se incluye una contraseña predeterminada ni se almacena en texto plano. El comando `create-admin` aplica un hash seguro y evita duplicar el correo. Roles iniciales: Administrador, Farmacéutico, Vendedor y Almacenero.

## Módulos y datos

El esquema incluye las 17 tablas principales solicitadas y una tabla adicional para mensajes del formulario de contacto. Las pantallas administrativas comparten CRUD, búsqueda y validaciones por restricciones de base de datos. Las compras confirman una línea de producto con lote, detalle, movimiento de entrada e incremento de inventario en una transacción. Las ventas descuentan stock de lotes no vencidos por FEFO, guardan el detalle por lote y el movimiento de salida en una transacción; generan comprobante imprimible y rechazan cantidades superiores al stock. Dashboard y reportes leen los datos almacenados. La gestión de usuarios, roles y empleados está incluida. El nombre visible y el de la base de datos son Farmacorp.

El acceso de escritura a los catálogos administrativos está limitado al Administrador. Farmacéutico y Vendedor pueden registrar ventas; Almacenero puede registrar compras. Todos los usuarios autenticados consultan módulos y reportes.

## Migraciones y pruebas

`Flask-Migrate` está integrado. Al cambiar modelos, usa `flask --app run.py db migrate -m "descripción"` y revisa la migración antes de `flask --app run.py db upgrade`. `pytest` ejecuta pruebas de landing, autenticación, sesión y cierre de sesión en SQLite aislado.

## Estructura

`app/__init__.py` configura el application factory; `app/models.py` contiene el modelo relacional; `app/auth.py` implementa sesiones; `app/routes.py` contiene los blueprints de operaciones, CRUD, dashboard y reportes; `app/templates/` y `app/static/` contienen la interfaz. `config.py`, `.env.example`, `run.py` y `tests/` completan el proyecto.
