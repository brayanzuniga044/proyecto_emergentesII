from datetime import datetime, date, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from uuid import uuid4
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for, send_file
from io import BytesIO
from flask_login import current_user, login_required
from sqlalchemy import func
from .extensions import db
from . import models as m

bp = Blueprint("main", __name__)

ENTITIES = {
    "usuarios": (m.Usuario, "Usuarios", ["nombre_usuario", "correo", "rol_id", "estado"]),
    "roles": (m.Rol, "Roles", ["nombre", "descripcion", "estado"]),
    "empleados": (m.Empleado, "Empleados", ["nombres", "apellidos", "documento", "cargo", "estado"]),
    "medicamentos": (m.Medicamento, "Medicamentos", ["nombre", "codigo_barras", "principio_activo", "precio_venta", "stock_minimo", "estado"]),
    "categorias": (m.Categoria, "Categorías", ["nombre", "descripcion", "estado"]),
    "laboratorios": (m.Laboratorio, "Laboratorios", ["nombre", "pais", "telefono", "correo", "estado"]),
    "proveedores": (m.Proveedor, "Proveedores", ["nombre_empresa", "nit", "telefono", "correo", "estado"]),
    "clientes": (m.Cliente, "Clientes", ["nombres", "apellidos", "documento", "telefono", "correo"]),
    "compras": (m.Compra, "Compras", ["numero_factura", "id_proveedor", "fecha_compra", "total", "estado"]),
    "detalle-compras": (m.DetalleCompra, "Detalles de compras", ["id_compra", "id_medicamento", "cantidad", "precio_unitario", "subtotal"]),
    "lotes": (m.Lote, "Lotes y vencimientos", ["codigo_lote", "id_medicamento", "fecha_vencimiento", "cantidad_disponible", "estado"]),
    "ventas": (m.Venta, "Ventas", ["numero_venta", "fecha_venta", "total", "metodo_pago", "estado"]),
    "detalle-ventas": (m.DetalleVenta, "Detalles de ventas", ["id_venta", "id_medicamento", "id_lote", "cantidad", "subtotal"]),
    "inventario": (m.Inventario, "Inventario", ["id_medicamento", "stock_actual", "stock_minimo", "ubicacion", "fecha_actualizacion"]),
    "movimientos": (m.MovimientoInventario, "Movimientos de inventario", ["id_medicamento", "tipo_movimiento", "cantidad", "stock_anterior", "stock_nuevo", "fecha_movimiento"]),
    "recetas": (m.Receta, "Recetas médicas", ["numero_receta", "id_cliente", "medico", "fecha_emision", "fecha_vencimiento", "estado"]),
    "detalle-recetas": (m.DetalleReceta, "Detalle de recetas", ["id_receta", "id_medicamento", "dosis", "frecuencia", "duracion", "cantidad"]),
    "contactos": (m.Contacto, "Mensajes de contacto", ["nombre", "correo", "mensaje", "fecha_contacto"]),
}


def roles_required(*roles):
    def decorate(fn):
        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role_name not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorate


@bp.get("/")
@bp.post("/")
def landing():
    if request.method == "POST":
        nombre=request.form.get("nombre", "").strip()
        correo=request.form.get("correo", "").strip().lower()
        mensaje=request.form.get("mensaje", "").strip()
        if not nombre or len(nombre) > 120 or "@" not in correo or not mensaje or len(mensaje) > 4000:
            flash("Completa nombre, correo válido y mensaje (máximo 4000 caracteres).", "danger")
        else:
            db.session.add(m.Contacto(nombre=nombre, correo=correo, mensaje=mensaje))
            db.session.commit()
            flash("Gracias por escribirnos. Recibimos tu mensaje.", "success")
        return redirect(url_for("main.landing") + "#contacto")
    return render_template("landing.html")


@bp.get("/dashboard")
@login_required
def dashboard():
    today = date.today()
    month_start = today.replace(day=1)
    sales_today = db.session.query(func.coalesce(func.sum(m.Venta.total), 0)).filter(func.date(m.Venta.fecha_venta) == today, m.Venta.estado == "completada").scalar()
    month_revenue = db.session.query(func.coalesce(func.sum(m.Venta.total), 0)).filter(m.Venta.fecha_venta >= month_start, m.Venta.estado == "completada").scalar()
    meds = m.Medicamento.query.filter_by(estado=True).count()
    clients = m.Cliente.query.count(); suppliers = m.Proveedor.query.filter_by(estado=True).count()
    low_stock = m.Inventario.query.filter(m.Inventario.stock_actual <= m.Inventario.stock_minimo).count()
    expiring = m.Lote.query.filter(m.Lote.cantidad_disponible > 0, m.Lote.fecha_vencimiento >= today,
                                    m.Lote.fecha_vencimiento <= today + timedelta(days=90)).count()
    recent_sales = m.Venta.query.order_by(m.Venta.fecha_venta.desc()).limit(6).all()
    daily = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        amount = db.session.query(func.coalesce(func.sum(m.Venta.total), 0)).filter(func.date(m.Venta.fecha_venta) == day, m.Venta.estado == "completada").scalar()
        daily.append({"label": day.strftime("%d/%m"), "total": float(amount or 0)})
    return render_template("dashboard.html", stats={"Medicamentos": meds, "Clientes": clients,
        "Proveedores": suppliers, "Ventas de hoy": float(sales_today or 0), "Ingresos del mes": float(month_revenue or 0),
        "Stock bajo": low_stock, "Por vencer (90 días)": expiring}, recent_sales=recent_sales, daily=daily)


@bp.get("/admin/<entity>/")
@roles_required("Administrador", "Farmacéutico", "Contador", "Vendedor", "Almacenero")
def list_entity(entity):
    if entity not in ENTITIES: abort(404)
    model, title, columns = ENTITIES[entity]
    query = model.query
    search = request.args.get("q", "").strip()
    if search:
        string_cols = [c for c in model.__table__.columns if isinstance(c.type, db.String)]
        if string_cols:
            from sqlalchemy import or_
            query = query.filter(or_(*(c.ilike(f"%{search}%") for c in string_cols)))
    items = query.order_by(model.__table__.primary_key.columns.values()[0].desc()).limit(250).all()
    return render_template("admin/list.html", entity=entity, title=title, columns=columns, items=items)


def parse_value(column, raw):
    if raw == "": return None
    typ = column.type
    if isinstance(typ, db.Boolean): return raw.lower() in ("1", "true", "on", "si", "sí")
    if isinstance(typ, db.Integer): return int(raw)
    if isinstance(typ, db.Numeric): return Decimal(raw)
    if isinstance(typ, db.DateTime): return datetime.fromisoformat(raw)
    if isinstance(typ, db.Date): return date.fromisoformat(raw)
    return raw.strip() if isinstance(raw, str) else raw


@bp.route("/admin/<entity>/nuevo", methods=["GET", "POST"])
@bp.route("/admin/<entity>/<int:item_id>/editar", methods=["GET", "POST"])
@roles_required("Administrador")
def edit_entity(entity, item_id=None):
    if entity not in ENTITIES: abort(404)
    model, title, _ = ENTITIES[entity]
    item = db.session.get(model, item_id) if item_id else model()
    if item_id and not item: abort(404)
    if request.method == "POST":
        try:
            for column in model.__table__.columns:
                name = column.name
                if column.primary_key or name in ("password_hash", "fecha_creacion", "ultimo_acceso", "fecha_registro", "fecha_actualizacion"):
                    continue
                field_name = name
                if model is m.Usuario and name == "id_rol": field_name = "rol_id"
                if model is m.Usuario and name == "id_empleado": field_name = "empleado_id"
                if isinstance(column.type, db.Boolean) and field_name not in request.form:
                    setattr(item, field_name, False)
                    continue
                if field_name not in request.form: continue
                raw = request.form.get(field_name, "")
                value = parse_value(column, raw)
                if value is not None or not column.nullable:
                    setattr(item, field_name, value)
            if model is m.Usuario:
                if not item_id:
                    item.nombre_usuario = request.form.get("nombre_usuario", "").strip()
                    item.correo = request.form.get("correo", "").strip().lower()
                password = request.form.get("password", "")
                if password: item.set_password(password)
                elif not item_id: raise ValueError("La contraseña inicial es obligatoria.")
            db.session.add(item); db.session.commit()
            flash(f"{title[:-1] if title.endswith('s') else title} guardado correctamente.", "success")
            return redirect(url_for("main.list_entity", entity=entity))
        except (ValueError, InvalidOperation) as exc:
            db.session.rollback(); flash(f"Revisa los datos: {exc}", "danger")
        except Exception:
            db.session.rollback(); flash("No se pudo guardar. Verifica campos únicos y relaciones requeridas.", "danger")
    fields = []
    for col in model.__table__.columns:
        if col.primary_key or col.name in ("password_hash", "fecha_creacion", "ultimo_acceso", "fecha_registro", "fecha_actualizacion"):
            continue
        if col.name == "estado" and model is m.Usuario: pass
        field_name = col.name
        if model is m.Usuario and field_name == "id_rol": field_name = "rol_id"
        if model is m.Usuario and field_name == "id_empleado": field_name = "empleado_id"
        fk = list(col.foreign_keys)
        choices = None
        if fk:
            target_model = {"roles": m.Rol, "empleados": m.Empleado, "categorias": m.Categoria, "laboratorios": m.Laboratorio,
                "proveedores": m.Proveedor, "clientes": m.Cliente, "medicamentos": m.Medicamento, "compras": m.Compra,
                "lotes": m.Lote, "ventas": m.Venta, "usuarios": m.Usuario, "recetas": m.Receta}.get(fk[0].target_fullname.split('.')[0])
            if target_model:
                pk_name = target_model.__table__.primary_key.columns.values()[0].name
                choices = [(str(getattr(row, pk_name)), str(getattr(row, "nombre", None) or getattr(row, "nombre_empresa", None) or getattr(row, "correo", None) or getattr(row, "numero_venta", None) or getattr(row, "codigo_lote", None) or getattr(row, "nombres", None) or getattr(row, pk_name))) for row in target_model.query.limit(500).all()]
        type_name = "text"
        if isinstance(col.type, db.Boolean): type_name = "checkbox"
        elif isinstance(col.type, db.Date): type_name = "date"
        elif isinstance(col.type, db.DateTime): type_name = "datetime-local"
        elif isinstance(col.type, db.Integer) or isinstance(col.type, db.Numeric): type_name = "number"
        fields.append({"name": field_name, "label": field_name.replace("_", " ").replace("id ", "ID ").title(), "type": type_name,
                       "required": not col.nullable and col.default is None and not col.server_default,
                       "value": getattr(item, field_name, None), "choices": choices,
                       "step": "0.01" if isinstance(col.type, db.Numeric) else "1"})
    if model is m.Usuario:
        fields.append({"name":"password", "label":"Contraseña" if not item_id else "Nueva contraseña (opcional)", "type":"password", "required":not item_id, "value":"", "choices":None})
    return render_template("admin/form.html", entity=entity, title=title, item=item, fields=fields)


@bp.post("/admin/<entity>/<int:item_id>/eliminar")
@roles_required("Administrador")
def delete_entity(entity, item_id):
    if entity not in ENTITIES: abort(404)
    model, title, _ = ENTITIES[entity]
    item = db.session.get(model, item_id)
    if not item: abort(404)
    try:
        if model in (m.Categoria, m.Laboratorio) and getattr(item, "medicamentos", []):
            flash("No se puede eliminar porque hay medicamentos relacionados.", "warning")
        elif model is m.Rol and item.usuarios:
            flash("No se puede eliminar un rol asignado a usuarios.", "warning")
        else:
            db.session.delete(item); db.session.commit(); flash("Registro eliminado.", "success")
    except Exception:
        db.session.rollback(); flash("No se pudo eliminar el registro relacionado.", "danger")
    return redirect(url_for("main.list_entity", entity=entity))


@bp.route("/compras/nueva", methods=["GET", "POST"])
@roles_required("Administrador", "Almacenero")
def new_purchase():
    if request.method == "POST":
        try:
            medication = db.session.get(m.Medicamento, int(request.form["medicamento_id"]))
            qty = int(request.form["cantidad"]); price = Decimal(request.form["precio_unitario"])
            supplier_id = int(request.form["proveedor_id"])
            expiry = date.fromisoformat(request.form["fecha_vencimiento"])
            if not medication or qty <= 0 or price < 0 or expiry < date.today(): raise ValueError("Medicamento, cantidad, precio o vencimiento inválido.")
            purchase = m.Compra(id_proveedor=supplier_id, id_usuario=current_user.id_usuario,
                numero_factura=request.form.get("numero_factura") or f"CMP-{uuid4().hex[:10].upper()}",
                subtotal=price*qty, impuesto=0, total=price*qty, estado="confirmada")
            db.session.add(purchase); db.session.flush()
            lot = m.Lote(id_medicamento=medication.id_medicamento, id_compra=purchase.id_compra,
                codigo_lote=request.form.get("codigo_lote") or f"LOT-{uuid4().hex[:8].upper()}", fecha_vencimiento=expiry,
                cantidad_inicial=qty, cantidad_disponible=qty, estado="activo")
            db.session.add(lot); db.session.flush()
            db.session.add(m.DetalleCompra(id_compra=purchase.id_compra, id_medicamento=medication.id_medicamento,
                cantidad=qty, precio_unitario=price, subtotal=price*qty))
            inventory = m.Inventario.query.filter_by(id_medicamento=medication.id_medicamento).with_for_update().first()
            before = inventory.stock_actual if inventory else 0
            if inventory: inventory.stock_actual += qty
            else:
                inventory = m.Inventario(id_medicamento=medication.id_medicamento, stock_actual=qty, stock_minimo=medication.stock_minimo)
                db.session.add(inventory)
            db.session.add(m.MovimientoInventario(id_medicamento=medication.id_medicamento, id_lote=lot.id_lote,
                id_usuario=current_user.id_usuario, tipo_movimiento="entrada", cantidad=qty, stock_anterior=before,
                stock_nuevo=before+qty, motivo=f"Compra {purchase.numero_factura}"))
            db.session.commit(); flash("Compra confirmada e inventario actualizado.", "success")
            return redirect(url_for("main.list_entity", entity="compras"))
        except (ValueError, KeyError, InvalidOperation) as exc:
            db.session.rollback(); flash(f"No se pudo registrar la compra: {exc}", "danger")
        except Exception:
            db.session.rollback(); flash("No se pudo registrar la compra. Revisa los datos ingresados.", "danger")
    return render_template("operations/purchase.html", suppliers=m.Proveedor.query.filter_by(estado=True).all(), medications=m.Medicamento.query.filter_by(estado=True).all())


@bp.route("/ventas/nueva", methods=["GET", "POST"])
@roles_required("Administrador", "Farmacéutico", "Vendedor")
def new_sale():
    if request.method == "POST":
        try:
            medication = db.session.get(m.Medicamento, int(request.form["medicamento_id"]))
            qty = int(request.form["cantidad"]); discount = Decimal(request.form.get("descuento", "0"))
            if not medication or not medication.estado or qty <= 0 or discount < 0: raise ValueError("Cantidad o medicamento inválido.")
            today = date.today()
            lots = m.Lote.query.filter(m.Lote.id_medicamento == medication.id_medicamento,
                m.Lote.cantidad_disponible > 0, m.Lote.fecha_vencimiento >= today,
                m.Lote.estado == "activo").order_by(m.Lote.fecha_vencimiento.asc()).with_for_update().all()
            total_stock = sum(l.cantidad_disponible for l in lots)
            if qty > total_stock: raise ValueError(f"Stock insuficiente. Disponible: {total_stock}.")
            if medication.requiere_receta:
                rec = m.Receta.query.filter_by(id_cliente=int(request.form.get("cliente_id") or 0), estado="vigente").filter(m.Receta.fecha_vencimiento >= today).first()
                if not rec: raise ValueError("Este medicamento requiere una receta vigente asociada al cliente.")
            subtotal = medication.precio_venta * qty
            if discount > subtotal: raise ValueError("El descuento no puede superar el subtotal.")
            sale = m.Venta(id_cliente=int(request.form["cliente_id"]) if request.form.get("cliente_id") else None,
                id_usuario=current_user.id_usuario, numero_venta=f"VTA-{uuid4().hex[:10].upper()}",
                subtotal=subtotal, descuento=discount, total=subtotal-discount,
                metodo_pago=request.form.get("metodo_pago", "Efectivo"), estado="completada")
            db.session.add(sale); db.session.flush()
            remaining = qty
            inventory = m.Inventario.query.filter_by(id_medicamento=medication.id_medicamento).with_for_update().first()
            before = inventory.stock_actual if inventory else total_stock
            for lot in lots:
                take = min(remaining, lot.cantidad_disponible)
                if take:
                    lot.cantidad_disponible -= take; remaining -= take
                    db.session.add(m.DetalleVenta(id_venta=sale.id_venta, id_medicamento=medication.id_medicamento,
                        id_lote=lot.id_lote, cantidad=take, precio_unitario=medication.precio_venta, subtotal=medication.precio_venta*take))
                    db.session.add(m.MovimientoInventario(id_medicamento=medication.id_medicamento, id_lote=lot.id_lote,
                        id_usuario=current_user.id_usuario, tipo_movimiento="salida", cantidad=take,
                        stock_anterior=before, stock_nuevo=before-take, motivo=f"Venta {sale.numero_venta}"))
                    before -= take
            if inventory: inventory.stock_actual -= qty
            elif qty: raise ValueError("El inventario aún no está inicializado para este medicamento.")
            db.session.commit(); flash(f"Venta {sale.numero_venta} registrada por Bs {sale.total}.", "success")
            return redirect(url_for("main.receipt", sale_id=sale.id_venta))
        except (ValueError, KeyError, InvalidOperation) as exc:
            db.session.rollback(); flash(f"No se pudo completar la venta: {exc}", "danger")
        except Exception:
            db.session.rollback(); flash("No se pudo completar la venta. Revisa los datos ingresados.", "danger")
    return render_template("operations/sale.html", medications=m.Medicamento.query.filter_by(estado=True).all(), clients=m.Cliente.query.order_by(m.Cliente.apellidos).all())


@bp.get("/ventas/<int:sale_id>/comprobante")
@login_required
def receipt(sale_id):
    sale = db.get_or_404(m.Venta, sale_id)
    return render_template("operations/receipt.html", sale=sale)


@bp.get("/reportes")
@login_required
def reports():
    start = request.args.get("desde", date.today().replace(day=1).isoformat())
    end = request.args.get("hasta", date.today().isoformat())
    try: start_date=date.fromisoformat(start); end_date=date.fromisoformat(end)
    except ValueError: abort(400)
    sales = m.Venta.query.filter(func.date(m.Venta.fecha_venta) >= start_date,
        func.date(m.Venta.fecha_venta) <= end_date).order_by(m.Venta.fecha_venta.desc()).all()
    return render_template("reports.html", sales=sales, start=start, end=end, total=sum((s.total for s in sales if s.estado=="completada"), Decimal("0.00")))


@bp.get("/reportes/exportar/<kind>")
@login_required
def export_reports(kind):
    if kind not in ("excel", "pdf"): abort(404)
    try:
        start = date.fromisoformat(request.args.get("desde", date.today().replace(day=1).isoformat()))
        end = date.fromisoformat(request.args.get("hasta", date.today().isoformat()))
    except ValueError:
        abort(400)
    sales = m.Venta.query.filter(func.date(m.Venta.fecha_venta) >= start,
        func.date(m.Venta.fecha_venta) <= end).order_by(m.Venta.fecha_venta.desc()).all()
    rows = [["Venta", "Fecha", "Cliente", "Método de pago", "Estado", "Total (Bs)"]]
    rows.extend([[s.numero_venta, s.fecha_venta.strftime("%d/%m/%Y %H:%M"),
        (s.cliente.nombres + " " + s.cliente.apellidos) if s.cliente else "Consumidor final",
        s.metodo_pago, s.estado, float(s.total)] for s in sales])
    output = BytesIO()
    if kind == "excel":
        from openpyxl import Workbook
        workbook = Workbook(); sheet = workbook.active; sheet.title = "Ventas"
        for row in rows: sheet.append(row)
        sheet.freeze_panes = "A2"; sheet.auto_filter.ref = sheet.dimensions
        for column, width in zip("ABCDEF", (18, 22, 28, 20, 16, 16)): sheet.column_dimensions[column].width = width
        workbook.save(output); mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"; suffix = "xlsx"
    else:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        doc = SimpleDocTemplate(output, pagesize=landscape(A4), rightMargin=14*mm, leftMargin=14*mm)
        data = [[Paragraph(str(cell), getSampleStyleSheet()["BodyText"]) for cell in row] for row in rows]
        table = Table(data, repeatRows=1, colWidths=[35*mm, 37*mm, 50*mm, 35*mm, 28*mm, 27*mm])
        table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#15324b")),
            ("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#dce4e9")),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f4f7fa")]),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
        doc.build([Paragraph("Farmacorp · Reporte de ventas", getSampleStyleSheet()["Title"]),
            Paragraph(f"Periodo: {start:%d/%m/%Y} al {end:%d/%m/%Y}", getSampleStyleSheet()["Normal"]), Spacer(1, 8*mm), table])
        mime = "application/pdf"; suffix = "pdf"
    output.seek(0)
    return send_file(output, mimetype=mime, as_attachment=True, download_name=f"farmacorp_ventas_{start}_{end}.{suffix}")
