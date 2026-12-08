from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from .extensions import db
from .models import Usuario

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        user = Usuario.query.filter_by(correo=request.form.get("correo", "").strip().lower()).first()
        password = request.form.get("password", "")
        if user and user.estado and user.check_password(password):
            login_user(user, remember=bool(request.form.get("remember")))
            user.ultimo_acceso = datetime.utcnow()
            db.session.commit()
            return redirect(request.args.get("next") or url_for("main.dashboard"))
        flash("Correo o contraseña incorrectos, o cuenta desactivada.", "danger")
    return render_template("auth/login.html")


@bp.post("/logout")
def logout():
    logout_user()
    flash("Sesión cerrada correctamente.", "success")
    return redirect(url_for("main.landing"))
