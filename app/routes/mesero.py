from functools import wraps
from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from ..extensions import db
from ..models.administrador import Administrador
from ..models.categoria import Categoria
from ..models.cliente import Cliente
from ..models.cocina import Cocina
from ..models.domicilio import Domicilio
from ..models.mesa import Mesa
from ..models.mesero import Mesero
from ..models.pago import Pago
from ..models.pedido import Pedido
from ..models.pedido_mesa import PedidoMesa
from ..models.producto import Producto
from ..services.pedidos import OrderValidationError, build_order

mesero_bp = Blueprint('mesero', __name__)
METODOS_PAGO = {'efectivo', 'tarjeta', 'transferencia', 'qr'}
ESTADOS_PAGO = {'pagado', 'rechazado'}


def require_mesero(view):
    @wraps(view)
    def decorated(*args, **kwargs):
        if not isinstance(current_user, (Mesero, Administrador)):
            flash('Acceso no autorizado.', 'danger')
            return redirect(url_for('auth.dashboard'))
        return view(*args, **kwargs)
    return decorated


def _pedido_visible(pedido_id):
    consulta = Pedido.query.filter_by(id=pedido_id)
    if isinstance(current_user, Mesero):
        consulta = consulta.filter(or_(
            Pedido.mesero_id == current_user.id,
            (Pedido.mesero_id.is_(None) & (Pedido.tipo == 'domicilio'))
        ))
    return consulta.first_or_404()


def _formulario_pedido():
    return render_template(
        'mesero/nuevo_pedido.html',
        mesas=Mesa.query.filter_by(estado='disponible').order_by(Mesa.numero).all(),
        categorias=Categoria.query.order_by(Categoria.nombre).all(),
        productos=Producto.query.filter_by(disponible=True).order_by(Producto.nombre).all(),
        clientes=Cliente.query.filter_by(activo=True).order_by(Cliente.nombre).all(),
        metodos_pago=sorted(METODOS_PAGO)
    )


@mesero_bp.route('/')
@login_required
@require_mesero
def index():
    estados_activos = ('pendiente', 'en_preparacion', 'listo')
    consulta = Pedido.query.filter(Pedido.estado.in_(estados_activos))
    if isinstance(current_user, Mesero):
        consulta = consulta.filter(or_(
            Pedido.mesero_id == current_user.id,
            (Pedido.mesero_id.is_(None) & (Pedido.tipo == 'domicilio'))
        ))
    pedidos_activos = consulta.order_by(Pedido.created_at.desc()).all()
    return render_template('mesero/index.html', pedidos=pedidos_activos)


@mesero_bp.route('/nuevo-pedido', methods=['GET', 'POST'])
@login_required
@require_mesero
def nuevo_pedido():
    if request.method == 'GET':
        return _formulario_pedido()

    tipo = request.form.get('tipo', '')
    if tipo not in {'salon', 'para_llevar', 'domicilio'}:
        flash('Selecciona un tipo de pedido válido.', 'danger')
        return _formulario_pedido()

    pedido_fields = {
        'mesero_id': current_user.id if isinstance(current_user, Mesero) else None,
        'observaciones': request.form.get('observaciones', '').strip() or None
    }

    mesa = None
    if tipo == 'salon':
        try:
            mesa_id = int(request.form.get('mesa_id', ''))
        except (TypeError, ValueError):
            flash('Selecciona una mesa disponible.', 'danger')
            return _formulario_pedido()
        mesa = Mesa.query.filter_by(
            id=mesa_id,
            estado='disponible'
        ).with_for_update().first()
        if mesa is None:
            flash('La mesa seleccionada ya no está disponible.', 'danger')
            return _formulario_pedido()

    cliente = None
    if tipo == 'domicilio':
        try:
            cliente_id = int(request.form.get('cliente_id', ''))
        except (TypeError, ValueError):
            flash('Selecciona un cliente registrado para el domicilio.', 'danger')
            return _formulario_pedido()
        cliente = Cliente.query.filter_by(id=cliente_id, activo=True).first()
        direccion = request.form.get('direccion', '').strip()
        referencia = request.form.get('referencia', '').strip()
        if cliente is None or not direccion or len(direccion) > 255 or len(referencia) > 255:
            flash('Verifica el cliente y la dirección del domicilio.', 'danger')
            return _formulario_pedido()
        pedido_fields['cliente_id'] = cliente.id

    try:
        pedido = build_order(
            tipo,
            request.form.getlist('producto_id'),
            request.form.getlist('cantidad'),
            request.form.getlist('nota'),
            **pedido_fields
        )
    except OrderValidationError as error:
        flash(str(error), 'danger')
        return _formulario_pedido()

    if mesa is not None:
        pedido.mesas_pedido.append(PedidoMesa(mesa=mesa))
        mesa.estado = 'ocupada'
    if cliente is not None:
        pedido.domicilio = Domicilio(
            cliente_id=cliente.id,
            direccion=direccion,
            referencia=referencia or None
        )

    db.session.add(pedido)
    db.session.commit()
    flash(f'Pedido #{pedido.id} creado exitosamente.', 'success')
    return redirect(url_for('mesero.index'))


@mesero_bp.route('/pedido/<int:pedido_id>')
@login_required
@require_mesero
def ver_pedido(pedido_id):
    pedido = _pedido_visible(pedido_id)
    return render_template(
        'mesero/ver_pedido.html',
        pedido=pedido,
        metodos_pago=sorted(METODOS_PAGO)
    )


@mesero_bp.route('/pedido/<int:pedido_id>/domicilio/en-ruta', methods=['POST'])
@login_required
@require_mesero
def marcar_en_ruta(pedido_id):
    pedido = _pedido_visible(pedido_id)
    if (pedido.tipo != 'domicilio' or pedido.estado != 'listo'
            or pedido.domicilio is None or pedido.domicilio.estado != 'pendiente'):
        flash('El domicilio debe estar listo y pendiente para salir a ruta.', 'warning')
    else:
        pedido.domicilio.estado = 'en_ruta'
        if isinstance(current_user, Mesero) and pedido.mesero_id is None:
            pedido.mesero_id = current_user.id
        db.session.commit()
        flash(f'El domicilio del pedido #{pedido.id} está en ruta.', 'success')
    return redirect(url_for('mesero.index'))


@mesero_bp.route('/pedido/<int:pedido_id>/entregar', methods=['POST'])
@login_required
@require_mesero
def entregar_pedido(pedido_id):
    pedido = _pedido_visible(pedido_id)
    if pedido.estado != 'listo':
        flash('El pedido aún no está listo para entregar.', 'warning')
    else:
        pedido.estado = 'entregado'
        if pedido.domicilio is not None:
            pedido.domicilio.estado = 'entregado'
        if isinstance(current_user, Mesero) and pedido.mesero_id is None:
            pedido.mesero_id = current_user.id
        for pedido_mesa in pedido.mesas_pedido:
            mesa = pedido_mesa.mesa
            otros_activos = Pedido.query.join(PedidoMesa).filter(
                PedidoMesa.mesa_id == mesa.id,
                Pedido.id != pedido.id,
                Pedido.estado.in_(('pendiente', 'en_preparacion', 'listo'))
            ).count()
            if otros_activos == 0:
                mesa.estado = 'disponible'
        db.session.commit()
        flash(f'Pedido #{pedido.id} marcado como entregado.', 'success')
    return redirect(url_for('mesero.index'))


@mesero_bp.route('/pedido/<int:pedido_id>/cancelar', methods=['POST'])
@login_required
@require_mesero
def cancelar_pedido(pedido_id):
    pedido = _pedido_visible(pedido_id)
    if pedido.estado not in ('pendiente', 'en_preparacion'):
        flash('Solo se pueden cancelar pedidos pendientes o en preparación.', 'warning')
        return redirect(url_for('mesero.ver_pedido', pedido_id=pedido_id))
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
    return redirect(url_for('mesero.index'))


@mesero_bp.route('/pedido/<int:pedido_id>/pago', methods=['POST'])
@login_required
@require_mesero
def actualizar_pago(pedido_id):
    pedido = _pedido_visible(pedido_id)
    metodo = request.form.get('metodo', '')
    estado = request.form.get('estado', '')
    if metodo not in METODOS_PAGO or estado not in ESTADOS_PAGO:
        flash('Selecciona un método y un estado de pago válidos.', 'danger')
    elif Decimal(pedido.total or 0) <= 0:
        flash('No se puede registrar un pago para un pedido sin total.', 'danger')
    elif any(pago.estado == 'pagado' for pago in pedido.pagos):
        flash('El pedido ya tiene un pago confirmado.', 'warning')
    else:
        pago_pendiente = next(
            (pago for pago in pedido.pagos if pago.estado == 'pendiente'),
            None
        )
        if pago_pendiente is None:
            pago_pendiente = Pago(pedido_id=pedido.id)
            db.session.add(pago_pendiente)
        pago_pendiente.metodo = metodo
        pago_pendiente.monto = pedido.total
        pago_pendiente.estado = estado
        db.session.commit()
        flash(f'Pago del pedido #{pedido.id} actualizado a {estado}.', 'success')
    return redirect(url_for('mesero.ver_pedido', pedido_id=pedido.id))
