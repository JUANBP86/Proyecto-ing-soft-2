from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import func, literal, select, union_all
from ..extensions import db
from ..models.administrador import Administrador
from ..models.mesero import Mesero
from ..models.cocina import Cocina
from ..models.cliente import Cliente
from ..models.producto import Producto
from ..models.categoria import Categoria
from ..models.mesa import Mesa
from ..models.pago import Pago
from ..models.pedido import Pedido
from ..models.pedido_mesa import PedidoMesa
from ..models.detalle_pedido import DetallePedido

admin_bp = Blueprint('admin', __name__)
USUARIO_MODELOS = {
    'admin': Administrador,
    'mesero': Mesero,
    'cocina': Cocina,
    'cliente': Cliente,
}
USUARIOS_POR_PAGINA = 20


def _pagina_actual():
    try:
        return max(1, int(request.args.get('page', 1)))
    except (TypeError, ValueError):
        return 1


def _datos_producto_desde_formulario():
    nombre = request.form.get('nombre', '').strip()
    descripcion = request.form.get('descripcion', '').strip()
    try:
        precio = Decimal(request.form.get('precio', ''))
        categoria_id = int(request.form.get('categoria_id', ''))
    except (InvalidOperation, TypeError, ValueError):
        return None, 'Ingresa un precio y una categoría válidos.'

    categoria = db.session.get(Categoria, categoria_id)
    if not nombre or len(nombre) > 120:
        return None, 'Ingresa un nombre válido (máximo 120 caracteres).'
    if len(descripcion) > 255:
        return None, 'La descripción no puede superar 255 caracteres.'
    if (not precio.is_finite() or precio <= 0
            or precio >= Decimal('100000000')
            or precio != precio.quantize(Decimal('1'))):
        return None, 'El precio debe ser un valor entero positivo en pesos colombianos.'
    if categoria is None:
        return None, 'Selecciona una categoría existente.'

    return {
        'nombre': nombre,
        'descripcion': descripcion or None,
        'precio': precio,
        'categoria_id': categoria.id,
        'disponible': request.form.get('disponible') == 'on',
    }, None


def _buscar_usuario(rol, usuario_id):
    modelo = USUARIO_MODELOS.get(rol)
    if modelo is None:
        abort(404)
    return modelo, db.get_or_404(modelo, usuario_id)


def require_admin(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not isinstance(current_user, Administrador):
            flash('Acceso restringido a administradores.', 'danger')
            return redirect(url_for('auth.dashboard'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/')
@login_required
@require_admin
def index():
    total_pedidos  = Pedido.query.count()
    pedidos_hoy    = Pedido.query.filter(
        db.func.date(Pedido.created_at) == db.func.current_date()
    ).count()
    pedidos_activos = Pedido.query.filter(
        Pedido.estado.in_(['pendiente', 'en_preparacion', 'listo'])
    ).count()
    return render_template('admin/index.html',
                           total_pedidos=total_pedidos,
                           pedidos_hoy=pedidos_hoy,
                           pedidos_activos=pedidos_activos)


# ── Usuarios ──────────────────────────────────────────────
@admin_bp.route('/usuarios')
@login_required
@require_admin
def usuarios():
    consultas = [
        select(
            modelo.id.label('id'),
            modelo.nombre.label('nombre'),
            modelo.email.label('email'),
            literal(rol).label('rol'),
            modelo.activo.label('activo'),
            modelo.created_at.label('created_at'),
        )
        for rol, modelo in USUARIO_MODELOS.items()
    ]
    union = union_all(*consultas).subquery()
    total = db.session.scalar(select(func.count()).select_from(union))
    pagina = _pagina_actual()
    filas = db.session.execute(
        select(union)
        .order_by(
            union.c.created_at.desc(),
            union.c.rol.asc(),
            union.c.id.desc(),
        )
        .offset((pagina - 1) * USUARIOS_POR_PAGINA)
        .limit(USUARIOS_POR_PAGINA)
    ).all()

    por_rol = {}
    for rol, modelo in USUARIO_MODELOS.items():
        ids = [fila.id for fila in filas if fila.rol == rol]
        por_rol[rol] = {
            usuario.id: usuario
            for usuario in modelo.query.filter(modelo.id.in_(ids)).all()
        } if ids else {}
    lista = [por_rol[fila.rol][fila.id] for fila in filas]
    return render_template(
        'admin/usuarios.html',
        usuarios=lista,
        pagina=pagina,
        total_paginas=max(1, (total + USUARIOS_POR_PAGINA - 1) // USUARIOS_POR_PAGINA),
    )


@admin_bp.route('/usuarios/nuevo', methods=['GET', 'POST'])
@login_required
@require_admin
def nuevo_usuario():
    if request.method == 'POST':
        nombre   = request.form.get('nombre', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        rol      = request.form.get('rol')

        modelo = USUARIO_MODELOS.get(rol)
        usuarios = tuple(USUARIO_MODELOS.values())
        if not nombre or len(nombre) > 100:
            flash('Ingresa un nombre válido (máximo 100 caracteres).', 'danger')
        elif '@' not in email or len(email) > 120 or any(c.isspace() for c in email):
            flash('Ingresa un correo electrónico válido.', 'danger')
        elif any(usuario.query.filter_by(email=email).first() for usuario in usuarios):
            flash('Ya existe un usuario con ese email.', 'danger')
        else:
            if modelo is None:
                flash('Rol inválido.', 'danger')
            elif len(password) < 8:
                flash('La contraseña debe tener al menos 8 caracteres.', 'danger')
            else:
                u = modelo(nombre=nombre, email=email)
                u.set_password(password)
                db.session.add(u)
                db.session.commit()
                flash('Usuario creado correctamente.', 'success')
                return redirect(url_for('admin.usuarios'))

    return render_template('admin/nuevo_usuario.html')


# ── Productos ─────────────────────────────────────────────
@admin_bp.route('/productos')
@login_required
@require_admin
def productos():
    productos_paginados = Producto.query.order_by(Producto.nombre).paginate(
        page=_pagina_actual(),
        per_page=20,
        error_out=False,
    )
    return render_template('admin/productos.html', productos=productos_paginados)


@admin_bp.route('/productos/nuevo', methods=['GET', 'POST'])
@login_required
@require_admin
def nuevo_producto():
    categorias = Categoria.query.all()
    if request.method == 'POST':
        datos, error = _datos_producto_desde_formulario()
        if error:
            flash(error, 'danger')
        else:
            db.session.add(Producto(**datos))
            db.session.commit()
            flash('Producto agregado.', 'success')
            return redirect(url_for('admin.productos'))

    return render_template('admin/nuevo_producto.html', categorias=categorias)


@admin_bp.route('/productos/<int:producto_id>/editar', methods=['GET', 'POST'])
@login_required
@require_admin
def editar_producto(producto_id):
    producto = db.get_or_404(Producto, producto_id)
    categorias = Categoria.query.order_by(Categoria.nombre).all()
    if request.method == 'POST':
        datos, error = _datos_producto_desde_formulario()
        if error:
            flash(error, 'danger')
        else:
            for campo, valor in datos.items():
                setattr(producto, campo, valor)
            db.session.commit()
            flash('Producto actualizado.', 'success')
            return redirect(url_for('admin.productos'))
    return render_template(
        'admin/editar_producto.html',
        producto=producto,
        categorias=categorias,
    )


@admin_bp.route('/productos/<int:producto_id>/eliminar', methods=['POST'])
@login_required
@require_admin
def eliminar_producto(producto_id):
    producto = db.get_or_404(Producto, producto_id)
    if DetallePedido.query.filter_by(producto_id=producto.id).first():
        producto.disponible = False
        db.session.commit()
        flash(
            'El producto tiene pedidos históricos; se ocultó del menú para conservarlos.',
            'warning',
        )
    else:
        db.session.delete(producto)
        db.session.commit()
        flash('Producto eliminado.', 'success')
    return redirect(url_for('admin.productos'))


@admin_bp.route('/usuarios/<rol>/<int:usuario_id>/editar', methods=['GET', 'POST'])
@login_required
@require_admin
def editar_usuario(rol, usuario_id):
    modelo, usuario = _buscar_usuario(rol, usuario_id)
    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        modelos = tuple(USUARIO_MODELOS.values())
        email_en_uso = any(
            otro_modelo.query.filter_by(email=email).first()
            for otro_modelo in modelos
            if otro_modelo is not modelo
        ) or modelo.query.filter(
            modelo.email == email,
            modelo.id != usuario.id,
        ).first()

        if not nombre or len(nombre) > 100:
            flash('Ingresa un nombre válido (máximo 100 caracteres).', 'danger')
        elif '@' not in email or len(email) > 120 or any(c.isspace() for c in email):
            flash('Ingresa un correo electrónico válido.', 'danger')
        elif email_en_uso:
            flash('Ya existe un usuario con ese email.', 'danger')
        elif password and len(password) < 8:
            flash('La contraseña debe tener al menos 8 caracteres.', 'danger')
        else:
            usuario.nombre = nombre
            usuario.email = email
            if password:
                usuario.set_password(password)
            db.session.commit()
            flash('Usuario actualizado.', 'success')
            return redirect(url_for('admin.usuarios'))
    return render_template('admin/editar_usuario.html', usuario=usuario)


@admin_bp.route('/usuarios/<rol>/<int:usuario_id>/estado', methods=['POST'])
@login_required
@require_admin
def alternar_estado_usuario(rol, usuario_id):
    modelo, usuario = _buscar_usuario(rol, usuario_id)
    if not usuario.activo:
        usuario.activo = True
    elif usuario.get_id() == current_user.get_id():
        flash('No puedes desactivar tu propia cuenta.', 'danger')
        return redirect(url_for('admin.usuarios'))
    elif modelo is Administrador and Administrador.query.filter_by(activo=True).count() <= 1:
        flash('No puedes desactivar al último administrador activo.', 'danger')
        return redirect(url_for('admin.usuarios'))
    else:
        usuario.activo = False
    db.session.commit()
    flash(
        f'Usuario {"activado" if usuario.activo else "desactivado"}.',
        'success',
    )
    return redirect(url_for('admin.usuarios'))


@admin_bp.route('/productos/<int:producto_id>/disponibilidad', methods=['POST'])
@login_required
@require_admin
def alternar_disponibilidad(producto_id):
    producto = db.get_or_404(Producto, producto_id)
    producto.disponible = not producto.disponible
    db.session.commit()
    flash(
        f'Producto {producto.nombre}: '
        f'{"disponible" if producto.disponible else "no disponible"}.',
        'success'
    )
    return redirect(url_for('admin.productos'))


# ── Mesas ─────────────────────────────────────────────────
@admin_bp.route('/mesas')
@login_required
@require_admin
def mesas():
    lista = Mesa.query.order_by(Mesa.numero).all()
    return render_template('admin/mesas.html', mesas=lista)


# ── Mesa CRUD ────────────────────────────────────────────
@admin_bp.route('/mesas/nueva', methods=['POST'])
@login_required
@require_admin
def nueva_mesa():
    numero = request.form.get('numero', '').strip()
    capacidad = request.form.get('capacidad', '').strip()
    try:
        numero_int = int(numero)
        capacidad_int = int(capacidad)
    except (ValueError, TypeError):
        flash('Número y capacidad deben ser enteros.', 'danger')
        return redirect(url_for('admin.mesas'))
    if numero_int < 1 or capacidad_int < 1:
        flash('Número y capacidad deben ser al menos 1.', 'danger')
        return redirect(url_for('admin.mesas'))
    if Mesa.query.filter_by(numero=numero_int).first():
        flash(f'Ya existe una mesa con el número {numero_int}.', 'danger')
        return redirect(url_for('admin.mesas'))
    db.session.add(Mesa(numero=numero_int, capacidad=capacidad_int))
    db.session.commit()
    flash(f'Mesa {numero_int} creada.', 'success')
    return redirect(url_for('admin.mesas'))


@admin_bp.route('/mesas/<int:mesa_id>/editar', methods=['POST'])
@login_required
@require_admin
def editar_mesa(mesa_id):
    mesa = db.get_or_404(Mesa, mesa_id)
    nuevo_numero = request.form.get('nuevo_numero', '').strip()
    nueva_capacidad = request.form.get('nueva_capacidad', '').strip()
    try:
        nuevo_numero_int = int(nuevo_numero)
        nueva_capacidad_int = int(nueva_capacidad)
    except (ValueError, TypeError):
        flash('Número y capacidad deben ser enteros.', 'danger')
        return redirect(url_for('admin.mesas'))
    if nuevo_numero_int < 1 or nueva_capacidad_int < 1:
        flash('Número y capacidad deben ser al menos 1.', 'danger')
        return redirect(url_for('admin.mesas'))
    conflicto = Mesa.query.filter(
        Mesa.numero == nuevo_numero_int,
        Mesa.id != mesa_id
    ).first()
    if conflicto:
        flash(f'Ya existe otra mesa con el número {nuevo_numero_int}.', 'danger')
        return redirect(url_for('admin.mesas'))
    mesa.numero = nuevo_numero_int
    mesa.capacidad = nueva_capacidad_int
    db.session.commit()
    flash(f'Mesa {nuevo_numero_int} actualizada.', 'success')
    return redirect(url_for('admin.mesas'))


@admin_bp.route('/mesas/<int:mesa_id>/eliminar', methods=['POST'])
@login_required
@require_admin
def eliminar_mesa(mesa_id):
    mesa = db.get_or_404(Mesa, mesa_id)
    activos = Pedido.query.join(PedidoMesa).filter(
        PedidoMesa.mesa_id == mesa_id,
        Pedido.estado.in_(['pendiente', 'en_preparacion', 'listo'])
    ).count()
    if activos > 0:
        flash('No se puede eliminar: la mesa tiene pedidos activos.', 'danger')
        return redirect(url_for('admin.mesas'))
    db.session.delete(mesa)
    db.session.commit()
    flash('Mesa eliminada.', 'success')
    return redirect(url_for('admin.mesas'))


# ── Cancelación de pedidos ────────────────────────────────
@admin_bp.route('/pedido/<int:pedido_id>/cancelar', methods=['POST'])
@login_required
@require_admin
def cancelar_pedido(pedido_id):
    pedido = db.get_or_404(Pedido, pedido_id)
    if pedido.estado not in ('pendiente', 'en_preparacion'):
        flash('Solo se pueden cancelar pedidos pendientes o en preparación.', 'warning')
        return redirect(url_for('admin.index'))
    pedido.estado = 'cancelado'
    for pedido_mesa in pedido.mesas_pedido:
        mesa = pedido_mesa.mesa
        otros_activos = Pedido.query.join(PedidoMesa).filter(
            PedidoMesa.mesa_id == mesa.id,
            Pedido.id != pedido.id,
            Pedido.estado.in_(('pendiente', 'en_preparacion', 'listo'))
        ).count()
        if otros_activos == 0:
            mesa.estado = 'disponible'
    if pedido.domicilio is not None:
        pedido.domicilio.estado = 'cancelado'
    db.session.commit()
    flash(f'Pedido #{pedido.id} cancelado.', 'success')
    return redirect(url_for('admin.index'))


@admin_bp.route('/reportes')
@login_required
@require_admin
def reportes():
    fecha_inicio_texto = request.args.get('desde', '').strip()
    fecha_fin_texto = request.args.get('hasta', '').strip()
    try:
        fecha_inicio = date.fromisoformat(fecha_inicio_texto) if fecha_inicio_texto else None
        fecha_fin = date.fromisoformat(fecha_fin_texto) if fecha_fin_texto else None
    except ValueError:
        fecha_inicio = fecha_fin = None
        flash('Las fechas del reporte no son válidas.', 'danger')
    if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
        fecha_inicio = fecha_fin = None
        flash('La fecha inicial no puede ser posterior a la fecha final.', 'danger')

    consulta = Pedido.query
    if fecha_inicio:
        consulta = consulta.filter(
            Pedido.created_at >= datetime.combine(fecha_inicio, time.min)
        )
    if fecha_fin:
        consulta = consulta.filter(
            Pedido.created_at < datetime.combine(fecha_fin + timedelta(days=1), time.min)
        )

    estado_rows = db.session.query(
        Pedido.estado, func.count(Pedido.id)
    ).filter(Pedido.id.in_(consulta.with_entities(Pedido.id))).group_by(Pedido.estado).all()
    pagos = db.session.query(func.coalesce(func.sum(Pago.monto), 0)).join(
        Pedido, Pago.pedido_id == Pedido.id
    ).filter(
        Pago.estado == 'pagado',
        Pedido.id.in_(consulta.with_entities(Pedido.id)),
    ).scalar()
    total_pedidos = consulta.count()
    pedidos = consulta.order_by(Pedido.created_at.desc()).paginate(
        page=_pagina_actual(),
        per_page=20,
        error_out=False,
    )
    return render_template(
        'admin/reportes.html',
        pedidos=pedidos,
        total_pedidos=total_pedidos,
        estados=dict(estado_rows),
        total_pagado=Decimal(pagos or 0),
        fecha_inicio=fecha_inicio_texto,
        fecha_fin=fecha_fin_texto,
    )
