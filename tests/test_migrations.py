from sqlalchemy import inspect
from sqlalchemy import text

from app import create_app
from app.extensions import db
from app.models import Empleado, Rol, Usuario


EXPECTED_TABLES = {
    "categorias",
    "clientes",
    "compras",
    "contactos",
    "detalle_compras",
    "detalle_recetas",
    "detalle_ventas",
    "empleados",
    "inventario",
    "laboratorios",
    "lotes",
    "medicamentos",
    "movimientos_inventario",
    "proveedores",
    "recetas",
    "roles",
    "usuarios",
    "ventas",
}


def test_alembic_upgrade_creates_schema_roles_and_login(tmp_path):
    database_path = tmp_path / "sigfar-migrations.sqlite"
    app = create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_path.as_posix()}",
        }
    )
    runner = app.test_cli_runner()

    history = runner.invoke(args=["db", "history"])
    assert history.exit_code == 0, history.output

    upgrade = runner.invoke(args=["db", "upgrade"])
    assert upgrade.exit_code == 0, upgrade.output

    with app.app_context():
        tables = set(inspect(db.engine).get_table_names())
        assert tables == EXPECTED_TABLES | {"alembic_version"}
        revision = db.session.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()
        assert revision == "9a8a37b89d58"

    init_db = runner.invoke(args=["init-db"])
    assert init_db.exit_code == 0, init_db.output

    with app.app_context():
        assert Rol.query.count() == 5
        role = Rol.query.filter_by(nombre="Administrador").one()
        employee = Empleado(
            nombres="Prueba",
            apellidos="Administrador",
            estado=True,
        )
        db.session.add(employee)
        db.session.flush()
        user = Usuario(
            rol_id=role.id_rol,
            empleado_id=employee.id_empleado,
            nombre_usuario="migration-test",
            correo="migration-test@example.com",
            estado=True,
        )
        user.set_password("test-password")
        db.session.add(user)
        db.session.commit()

    response = app.test_client().post(
        "/auth/login",
        data={
            "correo": "migration-test@example.com",
            "password": "test-password",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Dashboard" in response.data
