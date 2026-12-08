import click
from flask import Flask, render_template
from config import Config
from .extensions import csrf, db, login_manager, migrate


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    from . import models  # noqa: F401
    from .auth import bp as auth_bp
    from .routes import bp as main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    @app.cli.command("init-db")
    def init_db():
        """Create the schema and standard roles."""
        db.create_all()
        for role in ("Administrador", "Farmacéutico", "Contador", "Vendedor", "Almacenero"):
            if not models.Rol.query.filter_by(nombre=role).first():
                db.session.add(models.Rol(nombre=role, descripcion=f"Rol {role}", estado=True))
        db.session.commit()
        click.echo("Esquema creado y roles inicializados.")

    @app.cli.command("create-admin")
    @click.option("--email", default=None, help="Correo del administrador")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(email, password):
        """Create the first admin account from a securely entered password."""
        from .models import Empleado, Rol, Usuario
        email = email or app.config.get("ADMIN_EMAIL", "admin@farmacorp.local")
        role = Rol.query.filter_by(nombre="Administrador").first()
        if not role:
            raise click.ClickException("Ejecuta primero flask init-db.")
        if Usuario.query.filter_by(correo=email).first():
            raise click.ClickException("Ya existe un usuario con ese correo.")
        employee = Empleado(nombres="Administrador", apellidos="Farmacorp", cargo="Administrador", estado=True)
        db.session.add(employee)
        db.session.flush()
        user = Usuario(rol_id=role.id_rol, empleado_id=employee.id_empleado,
                       nombre_usuario=email.split("@")[0], correo=email, estado=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Administrador creado: {email}")

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    return app
