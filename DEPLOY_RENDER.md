# SIGFAR en Render con PostgreSQL nuevo

Esta guía es para iniciar una base PostgreSQL vacía. No copia datos de farmacop_db y no requiere MySQL ni XAMPP. Las migraciones se aplicarán únicamente a la base PostgreSQL nueva que selecciones.

## Configuración incluida

- config.py lee DATABASE_URL. En Render exige una URL PostgreSQL con psycopg; no cae a localhost ni a MySQL si falta.
- requirements.txt incluye psycopg[binary] y Gunicorn; no incluye un driver MySQL.
- Si DATABASE_URL no existe en desarrollo local, Flask usa SQLite en instance/sigfar-dev.sqlite.
- runtime.txt fija Python 3.12.8.
- Procfile y render.yaml inician run:app con Gunicorn en 0.0.0.0:$PORT.
- SECRET_KEY debe estar presente en producción. render.yaml pide a Render generarla.
- Alembic crea el esquema. init-db solo inserta los roles iniciales; no crea tablas.

## Crear los servicios

1. En Render crea una base PostgreSQL nueva y vacía. Elige la región que usarás para la aplicación.
2. Crea el Web Service desde el Blueprint del repositorio brayanzuniga044/proyecto_emergentesII y confirma el render.yaml. Si Render solicita DATABASE_URL, coloca la URL de la base nueva. No la guardes en GitHub.
3. Configura APP_ENV como production. SECRET_KEY debe ser un valor secreto generado por Render; PORT lo proporciona Render.
4. Conserva los comandos del Blueprint:
   - Build: pip install -r requirements.txt
   - Start: gunicorn run:app --bind 0.0.0.0:$PORT
5. Para una conexión entre servicios Render de la misma región, usa la URL interna de PostgreSQL. La configuración convierte las URLs postgres:// y postgresql:// a postgresql+psycopg://.

Render PostgreSQL gratis tiene 1 GB y vence 30 días después de crearse; luego hay 14 días para actualizar antes de que Render elimine la base y sus datos. Úsalo solo para una prueba temporal. Para datos reales o persistentes, elige PostgreSQL pagado o un proveedor externo con respaldo. Un Web Service gratuito se suspende tras 15 minutos sin tráfico y no tiene Shell; por eso la migración de abajo se ejecuta desde tu computadora usando la URL externa de PostgreSQL. La URL externa exige TLS; conserva el parámetro sslmode=require si Render lo incluye.

## Aplicar migraciones en la base nueva

Primero confirma en el panel que DATABASE_URL corresponde a la base PostgreSQL recién creada y vacía. No ejecutes este comando con una URL de otra base.

La cadena Alembic tiene una única rama: `4174111b7cfb` crea 17 tablas y `9a8a37b89d58` agrega `contactos`. El esquema final contiene 18 tablas: `categorias`, `clientes`, `compras`, `contactos`, `detalle_compras`, `detalle_recetas`, `detalle_ventas`, `empleados`, `inventario`, `laboratorios`, `lotes`, `medicamentos`, `movimientos_inventario`, `proveedores`, `recetas`, `roles`, `usuarios` y `ventas`. El catálogo se llama `medicamentos` en el código; no hay una tabla `productos`.

Antes de actualizar, confirma que Alembic muestra un solo `head` y esa cadena:

    flask --app run.py db heads
    flask --app run.py db history

`db upgrade` aplica todas las revisiones pendientes hasta `9a8a37b89d58`. No uses `db.create_all()` para inicializar producción: `init-db` solo inserta los roles y se ejecuta después de `db upgrade`.

### Si el Web Service tiene plan de pago y ofrece Shell

Abre la página Shell del Web Service y ejecuta:

    flask --app run.py db heads
    flask --app run.py db history
    flask --app run.py db upgrade
    flask --app run.py db current
    flask --app run.py init-db

La revisión actual debe ser 9a8a37b89d58. La primera migración crea el esquema operativo y la segunda agrega contactos. En conjunto crean 18 tablas. No ejecutes db downgrade.

### Si el Web Service usa el plan gratuito

El plan gratuito no ofrece Shell. Desde PowerShell en tu computadora, con el repositorio local actualizado:

1. Instala requisitos y activa el entorno virtual:

    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

2. Pega la URL externa en el prompt seguro de PowerShell. No la pongas en el comando, en un archivo del repositorio ni en el chat:

    $secureUrl = Read-Host "URL externa de PostgreSQL de Render" -AsSecureString
    $urlPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureUrl)
    try {
        $env:DATABASE_URL = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($urlPointer)
        $env:APP_ENV = "development"
        flask --app run.py db upgrade
        if ($LASTEXITCODE -ne 0) { throw "Falló flask db upgrade; revisa el log antes de reintentar." }
        flask --app run.py db current
        if ($LASTEXITCODE -ne 0) { throw "No se pudo comprobar la revisión Alembic." }
        flask --app run.py init-db
        if ($LASTEXITCODE -ne 0) { throw "No se pudieron insertar los roles." }
        flask --app run.py create-admin --email tu-correo@dominio.com
        if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el administrador." }
    }
    finally {
        Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
        Remove-Item Env:APP_ENV -ErrorAction SilentlyContinue
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($urlPointer)
    }

La entrada de contraseña de create-admin es oculta y no se incluye en el comando. En este flujo APP_ENV=development solo evita exigir la SECRET_KEY de producción para el proceso CLI local; DATABASE_URL sigue apuntando a PostgreSQL. No cambies la variable APP_ENV configurada en Render.

Para comprobar las tablas desde la consola SQL de la base PostgreSQL de Render, consulta las 18 tablas esperadas:

    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = 'public'
      AND table_name IN (
        'categorias', 'clientes', 'compras', 'contactos', 'detalle_compras',
        'detalle_recetas', 'detalle_ventas', 'empleados', 'inventario',
        'laboratorios', 'lotes', 'medicamentos', 'movimientos_inventario',
        'proveedores', 'recetas', 'roles', 'usuarios', 'ventas'
      )
    ORDER BY table_name;

El resultado debe contener las 18 filas. Verifica también la revisión aplicada:

    SELECT version_num FROM alembic_version;

## Crear roles y administrador

Después de db upgrade, init-db inserta los roles estándar de SIGFAR y es idempotente: si ya existen, no los duplica. Luego create-admin solicita dos veces una contraseña, la oculta mientras la escribes y guarda su hash. No hay usuario ni contraseña predeterminados.

No ejecutes create-admin antes de init-db. No pongas la contraseña en la línea de comandos. El administrador se crea solo en la PostgreSQL a la que apunte DATABASE_URL.

## Verificación

- flask --app run.py db current debe mostrar 9a8a37b89d58.
- Abre la URL onrender.com y comprueba la página pública y los recursos estáticos.
- Entra a /auth/login con el correo y la contraseña que acabas de crear.
- Comprueba el panel, catálogo, operaciones y reportes.
- En los logs de Render confirma que la app conecta a PostgreSQL.

Si una migración falla, detente y revisa el log y DATABASE_URL. No ejecutes downgrade ni cambies la base hasta entender el error.

## Error ModuleNotFoundError: No module named 'your_application'

La cadena your_application no existe en este repositorio y es solo un nombre de ejemplo. run.py exporta el objeto Flask app; el comando correcto de SIGFAR es:

    gunicorn run:app --bind 0.0.0.0:$PORT

render.yaml y Procfile ya contienen ese comando. Si Render sigue mostrando el error, corrige el Start Command guardado en el servicio: abre Settings, sección Build & Deploy, cambia Start Command por el comando anterior y guarda. Después ejecuta Manual Deploy → Deploy latest commit. Un servicio creado directamente desde el Dashboard puede conservar un comando configurado allí; editar render.yaml en GitHub no actualiza por sí solo un servicio que no esté gestionado por un Blueprint. Si el servicio sí usa un Blueprint, sincroniza el Blueprint con la rama main.
