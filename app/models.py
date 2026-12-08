from datetime import datetime, date
from decimal import Decimal
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash
from .extensions import db, login_manager

money = lambda: db.Numeric(12, 2)


class Rol(db.Model):
    __tablename__ = "roles"
    id_rol = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(60), unique=True, nullable=False)
    descripcion = db.Column(db.String(255))
    estado = db.Column(db.Boolean, default=True, nullable=False)
    usuarios = db.relationship("Usuario", back_populates="rol")


class Empleado(db.Model):
    __tablename__ = "empleados"
    id_empleado = db.Column(db.Integer, primary_key=True)
    nombres = db.Column(db.String(100), nullable=False)
    apellidos = db.Column(db.String(100), nullable=False)
    documento = db.Column(db.String(30), unique=True)
    telefono = db.Column(db.String(30))
    direccion = db.Column(db.String(255))
    cargo = db.Column(db.String(80))
    fecha_contratacion = db.Column(db.Date)
    estado = db.Column(db.Boolean, default=True, nullable=False)
    usuario = db.relationship("Usuario", back_populates="empleado", uselist=False)


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"
    id_usuario = db.Column(db.Integer, primary_key=True)
    id = property(lambda self: self.id_usuario)
    rol_id = db.Column("id_rol", db.ForeignKey("roles.id_rol"), nullable=False)
    empleado_id = db.Column("id_empleado", db.ForeignKey("empleados.id_empleado"), unique=True)
    nombre_usuario = db.Column(db.String(80), unique=True, nullable=False)
    correo = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    estado = db.Column(db.Boolean, default=True, nullable=False)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ultimo_acceso = db.Column(db.DateTime)
    rol = db.relationship("Rol", back_populates="usuarios")
    empleado = db.relationship("Empleado", back_populates="usuario")
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)
    @property
    def role_name(self): return self.rol.nombre if self.rol else ""


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Usuario, int(user_id))


class Categoria(db.Model):
    __tablename__ = "categorias"
    id_categoria = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    descripcion = db.Column(db.Text)
    estado = db.Column(db.Boolean, default=True, nullable=False)
    medicamentos = db.relationship("Medicamento", back_populates="categoria")


class Laboratorio(db.Model):
    __tablename__ = "laboratorios"
    id_laboratorio = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), unique=True, nullable=False)
    pais = db.Column(db.String(80))
    telefono = db.Column(db.String(30))
    correo = db.Column(db.String(160))
    direccion = db.Column(db.String(255))
    estado = db.Column(db.Boolean, default=True, nullable=False)
    medicamentos = db.relationship("Medicamento", back_populates="laboratorio")


class Proveedor(db.Model):
    __tablename__ = "proveedores"
    id_proveedor = db.Column(db.Integer, primary_key=True)
    nombre_empresa = db.Column(db.String(150), nullable=False)
    nit = db.Column(db.String(30), unique=True)
    telefono = db.Column(db.String(30))
    correo = db.Column(db.String(160))
    direccion = db.Column(db.String(255))
    estado = db.Column(db.Boolean, default=True, nullable=False)
    compras = db.relationship("Compra", back_populates="proveedor")


class Cliente(db.Model):
    __tablename__ = "clientes"
    id_cliente = db.Column(db.Integer, primary_key=True)
    nombres = db.Column(db.String(100), nullable=False)
    apellidos = db.Column(db.String(100), nullable=False)
    documento = db.Column(db.String(30), unique=True)
    telefono = db.Column(db.String(30))
    correo = db.Column(db.String(160))
    direccion = db.Column(db.String(255))
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ventas = db.relationship("Venta", back_populates="cliente")
    recetas = db.relationship("Receta", back_populates="cliente")


class Medicamento(db.Model):
    __tablename__ = "medicamentos"
    id_medicamento = db.Column(db.Integer, primary_key=True)
    id_categoria = db.Column(db.Integer, db.ForeignKey("categorias.id_categoria"), nullable=False)
    id_laboratorio = db.Column(db.Integer, db.ForeignKey("laboratorios.id_laboratorio"), nullable=False)
    codigo_barras = db.Column(db.String(80), unique=True, index=True)
    nombre = db.Column(db.String(150), nullable=False, index=True)
    principio_activo = db.Column(db.String(150))
    concentracion = db.Column(db.String(80))
    presentacion = db.Column(db.String(80))
    descripcion = db.Column(db.Text)
    precio_compra = db.Column(money(), nullable=False, default=0)
    precio_venta = db.Column(money(), nullable=False, default=0)
    stock_minimo = db.Column(db.Integer, nullable=False, default=0)
    requiere_receta = db.Column(db.Boolean, nullable=False, default=False)
    estado = db.Column(db.Boolean, nullable=False, default=True)
    categoria = db.relationship("Categoria", back_populates="medicamentos")
    laboratorio = db.relationship("Laboratorio", back_populates="medicamentos")
    lotes = db.relationship("Lote", back_populates="medicamento")
    inventario = db.relationship("Inventario", back_populates="medicamento", uselist=False)


class Compra(db.Model):
    __tablename__ = "compras"
    id_compra = db.Column(db.Integer, primary_key=True)
    id_proveedor = db.Column(db.Integer, db.ForeignKey("proveedores.id_proveedor"), nullable=False)
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=False)
    numero_factura = db.Column(db.String(80), unique=True)
    fecha_compra = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    subtotal = db.Column(money(), nullable=False, default=0)
    impuesto = db.Column(money(), nullable=False, default=0)
    total = db.Column(money(), nullable=False, default=0)
    estado = db.Column(db.String(20), nullable=False, default="confirmada")
    proveedor = db.relationship("Proveedor", back_populates="compras")
    detalles = db.relationship("DetalleCompra", back_populates="compra", cascade="all, delete-orphan")


class DetalleCompra(db.Model):
    __tablename__ = "detalle_compras"
    id_detalle_compra = db.Column(db.Integer, primary_key=True)
    id_compra = db.Column(db.Integer, db.ForeignKey("compras.id_compra"), nullable=False)
    id_medicamento = db.Column(db.Integer, db.ForeignKey("medicamentos.id_medicamento"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(money(), nullable=False)
    subtotal = db.Column(money(), nullable=False)
    compra = db.relationship("Compra", back_populates="detalles")
    medicamento = db.relationship("Medicamento")


class Lote(db.Model):
    __tablename__ = "lotes"
    id_lote = db.Column(db.Integer, primary_key=True)
    id_medicamento = db.Column(db.Integer, db.ForeignKey("medicamentos.id_medicamento"), nullable=False, index=True)
    id_compra = db.Column(db.Integer, db.ForeignKey("compras.id_compra"))
    codigo_lote = db.Column(db.String(80), nullable=False)
    fecha_fabricacion = db.Column(db.Date)
    fecha_vencimiento = db.Column(db.Date, nullable=False, index=True)
    cantidad_inicial = db.Column(db.Integer, nullable=False)
    cantidad_disponible = db.Column(db.Integer, nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="activo")
    medicamento = db.relationship("Medicamento", back_populates="lotes")


class Venta(db.Model):
    __tablename__ = "ventas"
    id_venta = db.Column(db.Integer, primary_key=True)
    id_cliente = db.Column(db.Integer, db.ForeignKey("clientes.id_cliente"))
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=False)
    numero_venta = db.Column(db.String(80), unique=True, nullable=False)
    fecha_venta = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    subtotal = db.Column(money(), nullable=False)
    descuento = db.Column(money(), nullable=False, default=0)
    total = db.Column(money(), nullable=False)
    metodo_pago = db.Column(db.String(30), nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="completada")
    cliente = db.relationship("Cliente", back_populates="ventas")
    detalles = db.relationship("DetalleVenta", back_populates="venta", cascade="all, delete-orphan")


class DetalleVenta(db.Model):
    __tablename__ = "detalle_ventas"
    id_detalle_venta = db.Column(db.Integer, primary_key=True)
    id_venta = db.Column(db.Integer, db.ForeignKey("ventas.id_venta"), nullable=False)
    id_medicamento = db.Column(db.Integer, db.ForeignKey("medicamentos.id_medicamento"), nullable=False)
    id_lote = db.Column(db.Integer, db.ForeignKey("lotes.id_lote"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(money(), nullable=False)
    subtotal = db.Column(money(), nullable=False)
    venta = db.relationship("Venta", back_populates="detalles")
    medicamento = db.relationship("Medicamento")
    lote = db.relationship("Lote")


class Inventario(db.Model):
    __tablename__ = "inventario"
    id_inventario = db.Column(db.Integer, primary_key=True)
    id_medicamento = db.Column(db.Integer, db.ForeignKey("medicamentos.id_medicamento"), unique=True, nullable=False)
    stock_actual = db.Column(db.Integer, nullable=False, default=0)
    stock_minimo = db.Column(db.Integer, nullable=False, default=0)
    ubicacion = db.Column(db.String(100))
    fecha_actualizacion = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    medicamento = db.relationship("Medicamento", back_populates="inventario")


class MovimientoInventario(db.Model):
    __tablename__ = "movimientos_inventario"
    id_movimiento = db.Column(db.Integer, primary_key=True)
    id_medicamento = db.Column(db.Integer, db.ForeignKey("medicamentos.id_medicamento"), nullable=False)
    id_lote = db.Column(db.Integer, db.ForeignKey("lotes.id_lote"))
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=False)
    tipo_movimiento = db.Column(db.String(30), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    stock_anterior = db.Column(db.Integer, nullable=False)
    stock_nuevo = db.Column(db.Integer, nullable=False)
    motivo = db.Column(db.String(255))
    fecha_movimiento = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)


class Receta(db.Model):
    __tablename__ = "recetas"
    id_receta = db.Column(db.Integer, primary_key=True)
    id_cliente = db.Column(db.Integer, db.ForeignKey("clientes.id_cliente"), nullable=False)
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=False)
    numero_receta = db.Column(db.String(80), unique=True, nullable=False)
    medico = db.Column(db.String(120), nullable=False)
    fecha_emision = db.Column(db.Date, nullable=False)
    fecha_vencimiento = db.Column(db.Date, nullable=False)
    observaciones = db.Column(db.Text)
    estado = db.Column(db.String(20), nullable=False, default="vigente")
    cliente = db.relationship("Cliente", back_populates="recetas")
    detalles = db.relationship("DetalleReceta", back_populates="receta", cascade="all, delete-orphan")


class DetalleReceta(db.Model):
    __tablename__ = "detalle_recetas"
    id_detalle_receta = db.Column(db.Integer, primary_key=True)
    id_receta = db.Column(db.Integer, db.ForeignKey("recetas.id_receta"), nullable=False)
    id_medicamento = db.Column(db.Integer, db.ForeignKey("medicamentos.id_medicamento"), nullable=False)
    dosis = db.Column(db.String(100))
    frecuencia = db.Column(db.String(100))
    duracion = db.Column(db.String(100))
    cantidad = db.Column(db.Integer, nullable=False)
    receta = db.relationship("Receta", back_populates="detalles")
    medicamento = db.relationship("Medicamento")


class Contacto(db.Model):
    __tablename__ = "contactos"
    id_contacto = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    correo = db.Column(db.String(160), nullable=False, index=True)
    mensaje = db.Column(db.Text, nullable=False)
    fecha_contacto = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
