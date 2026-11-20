from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models.cliente import Cliente
from ..models.domicilio import Domicilio
from ..models.pago import Pago
from ..models.pedido import Pedido
from ..models.producto import Producto
from ..models.categoria import Categoria
from ..services.pedidos import OrderValidationError, build_order

cliente_bp = Blueprint('cliente', __name__)
METODOS_PAGO = {'efectivo', 'tarjeta', 'transferencia', 'qr'}


def require_cliente(view):
    @wraps(view)
    def decorated(*args, **kwargs):
        if not isinstance(current_user, Cliente):
            abort(403)
        return view(*args, **kwargs)
    return decorated


@cliente_bp.route('/')
@login_required
@require_cliente
def index():
    return redirect(url_for('cliente.menu'))


@cliente_bp.route('/menu', methods=['GET', 'POST'])
@login_required
@require_cliente
def menu():
    categorias = Categoria.query.order_by(Categoria.nombre).all()
    productos = Producto.query.filter_by(disponible=True).order_by(Producto.nombre).all()

    if request.method == 'POST':
        direccion = request.form.get('direccion', '').strip()
        referencia = request.form.get('referencia', '').strip()
        metodo = request.form.get('metodo', '')

        if not direccion or len(direccion) > 255:
            flash('La dirección es obligatoria y no debe superar 255 caracteres.', 'danger')
        elif len(referencia) > 255:
            flash('La referencia no debe superar 255 caracteres.', 'danger')
        elif metodo not in METODOS_PAGO:
            flash('Selecciona un método de pago válido.', 'danger')
        else:
            try:
                pedido = build_order(
                    'domicilio',
                    request.form.getlist('producto_id'),
                    request.form.getlist('cantidad'),
                    request.form.getlist('nota'),
                    cliente_id=current_user.id,
                    observaciones=request.form.get('observaciones', '').strip() or None
                )
            except OrderValidationError as error:
                flash(str(error), 'danger')
            else:
                pedido.domicilio = Domicilio(
                    cliente_id=current_user.id,
                    direccion=direccion,
                    referencia=referencia or None
                )
                pedido.pagos.append(Pago(
                    metodo=metodo,
                    monto=pedido.total,
                    estado='pendiente'
                ))
                db.session.add(pedido)
                db.session.commit()
                flash('Pedido creado. El pago quedó pendiente de confirmación.', 'success')
                return redirect(url_for('cliente.pedido', pedido_id=pedido.id))

    return render_template(
        'cliente/menu.html',
        categorias=categorias,
        productos=productos,
        metodos_pago=sorted(METODOS_PAGO)
    )


@cliente_bp.route('/pedidos')
@login_required
@require_cliente
def pedidos():
    historial = Pedido.query.filter_by(
        cliente_id=current_user.id
    ).order_by(Pedido.created_at.desc()).all()
    return render_template('cliente/pedidos.html', pedidos=historial)


@cliente_bp.route('/pedido/<int:pedido_id>')
@login_required
@require_cliente
def pedido(pedido_id):
    pedido_actual = Pedido.query.filter_by(
        id=pedido_id,
        cliente_id=current_user.id
    ).first_or_404()
    return render_template('cliente/pedido.html', pedido=pedido_actual)
