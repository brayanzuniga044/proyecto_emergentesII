import pytest
from app import create_app
from app.extensions import db
from datetime import date, timedelta
from decimal import Decimal
from app.models import Rol, Empleado, Usuario, Categoria, Laboratorio, Proveedor, Medicamento, Inventario, Lote


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "SECRET_KEY": "test"})
    with app.app_context():
        db.create_all()
        role = Rol(nombre="Administrador", estado=True)
        db.session.add(role); db.session.flush()
        employee = Empleado(nombres="Test", apellidos="Admin", estado=True)
        db.session.add(employee); db.session.flush()
        user = Usuario(rol_id=role.id_rol, empleado_id=employee.id_empleado,
            nombre_usuario="admin", correo="admin@test.local", estado=True)
        user.set_password("secret123")
        db.session.add(user); db.session.commit()
        yield app
        db.session.remove(); db.drop_all()


@pytest.fixture()
def client(app): return app.test_client()


def test_public_landing_and_login(client):
    assert client.get("/").status_code == 200
    response = client.post("/auth/login", data={"correo":"admin@test.local", "password":"secret123"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_public_contact_is_stored(app, client):
    response = client.post("/", data={"nombre":"María Pérez", "correo":"maria@example.com",
        "mensaje":"Quiero conocer SIGFAR."}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Recibimos tu mensaje" in response.data
    with app.app_context():
        from app.models import Contacto
        assert Contacto.query.filter_by(correo="maria@example.com").count() == 1


def test_wrong_password_is_rejected(client):
    response = client.post("/auth/login", data={"correo":"admin@test.local", "password":"wrong"}, follow_redirects=True)
    assert b"incorrectos" in response.data


def test_authenticated_logout(client):
    client.post("/auth/login", data={"correo":"admin@test.local", "password":"secret123"})
    assert client.post("/auth/logout", follow_redirects=True).status_code == 200
    assert b"Iniciar sesi\xc3\xb3n" in client.get("/").data


def test_admin_can_open_catalog_forms(client):
    client.post("/auth/login", data={"correo":"admin@test.local", "password":"secret123"})
    assert client.get("/admin/medicamentos/nuevo").status_code == 200


def test_admin_can_create_catalog_record(app, client):
    client.post("/auth/login", data={"correo":"admin@test.local", "password":"secret123"})
    response = client.post("/admin/categorias/nuevo", data={"nombre":"Antibióticos",
        "descripcion":"Uso bajo prescripción", "estado":"true"}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert Categoria.query.filter_by(nombre="Antibióticos").one().estado is True


def test_purchase_and_fefo_sale_keep_inventory_and_lots_in_sync(app, client):
    with app.app_context():
        category = Categoria(nombre="Analgésicos", estado=True)
        laboratory = Laboratorio(nombre="Laboratorio Uno", estado=True)
        supplier = Proveedor(nombre_empresa="Proveedor Uno", estado=True)
        db.session.add_all([category, laboratory, supplier]); db.session.flush()
        medication = Medicamento(id_categoria=category.id_categoria, id_laboratorio=laboratory.id_laboratorio,
            nombre="Paracetamol", precio_compra=Decimal("2.50"), precio_venta=Decimal("5.00"),
            stock_minimo=2, requiere_receta=False, estado=True)
        db.session.add(medication); db.session.commit()
        medication_id, supplier_id = medication.id_medicamento, supplier.id_proveedor
    client.post("/auth/login", data={"correo":"admin@test.local", "password":"secret123"})
    response = client.post("/compras/nueva", data={"proveedor_id":supplier_id,
        "medicamento_id":medication_id, "cantidad":"8", "precio_unitario":"2.50",
        "fecha_vencimiento":(date.today()+timedelta(days=300)).isoformat()}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        stock = Inventario.query.filter_by(id_medicamento=medication_id).one().stock_actual
        assert stock == 8
    response = client.post("/ventas/nueva", data={"medicamento_id":medication_id,
        "cantidad":"3", "descuento":"0", "metodo_pago":"Efectivo"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"VTA-" in response.data
    with app.app_context():
        assert Inventario.query.filter_by(id_medicamento=medication_id).one().stock_actual == 5
        assert Lote.query.filter_by(id_medicamento=medication_id).one().cantidad_disponible == 5
