from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from decimal import Decimal, InvalidOperation
from ..extensions import db
from ..models.administrador import Administrador
from ..models.mesero import Mesero
from ..models.cocina import Cocina
from ..models.cliente import Cliente
from ..models.producto import Producto
from ..models.categoria import Categoria
from ..models.mesa import Mesa
from ..models.pedido import Pedido
from ..models.pedido_mesa import PedidoMesa

admin_bp = Blueprint('admin', __name__)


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
    lista = []
    for modelo in (Administrador, Mesero, Cocina, Cliente):
        lista.extend(modelo.query.all())
    return render_template('admin/usuarios.html', usuarios=lista)


@admin_bp.route('/usuarios/nuevo', methods=['GET', 'POST'])
@login_required
@require_admin
def nuevo_usuario():
    if request.method == 'POST':
        nombre   = request.form.get('nombre', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        rol      = request.form.get('rol')

        modelos = {
            'admin': Administrador,
            'mesero': Mesero,
            'cocina': Cocina,
            'cliente': Cliente,
        }

        modelo = modelos.get(rol)
        usuarios = (Administrador, Mesero, Cocina, Cliente)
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
    lista = Producto.query.all()
    return render_template('admin/productos.html', productos=lista)


@admin_bp.route('/productos/nuevo', methods=['GET', 'POST'])
@login_required
@require_admin
def nuevo_producto():
    categorias = Categoria.query.all()
    if request.method == 'POST':
        nombre       = request.form.get('nombre', '').strip()
        descripcion  = request.form.get('descripcion', '').strip()
        precio_texto = request.form.get('precio', '')
        categoria_texto = request.form.get('categoria_id', '')
        disponible   = request.form.get('disponible') == 'on'

        try:
            precio = Decimal(precio_texto)
            categoria_id = int(categoria_texto)
        except (InvalidOperation, TypeError, ValueError):
            flash('Ingresa un precio y una categoría válidos.', 'danger')
        else:
            categoria = db.session.get(Categoria, categoria_id)
            if not nombre or len(nombre) > 120:
                flash('Ingresa un nombre válido (máximo 120 caracteres).', 'danger')
            elif len(descripcion) > 255:
                flash('La descripción no puede superar 255 caracteres.', 'danger')
            elif (not precio.is_finite() or precio <= 0
                  or precio >= Decimal('100000000')
                  or precio != precio.quantize(Decimal('0.01'))):
                flash('El precio debe ser mayor que cero y tener máximo dos decimales.', 'danger')
            elif categoria is None:
                flash('Selecciona una categoría existente.', 'danger')
            else:
                p = Producto(nombre=nombre, descripcion=descripcion or None,
                             precio=precio, categoria_id=categoria.id,
                             disponible=disponible)
                db.session.add(p)
                db.session.commit()
                flash('Producto agregado.', 'success')
                return redirect(url_for('admin.productos'))

    return render_template('admin/nuevo_producto.html', categorias=categorias)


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
