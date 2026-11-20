from decimal import Decimal

from ..models.detalle_pedido import DetallePedido
from ..models.pedido import Pedido
from ..models.producto import Producto


class OrderValidationError(ValueError):
    pass


def build_order(tipo, productos_ids, cantidades, notas, **pedido_fields):
    if not productos_ids:
        raise OrderValidationError('Debe agregar al menos un producto al pedido.')
    if len(productos_ids) != len(cantidades) or len(productos_ids) != len(notas):
        raise OrderValidationError('Los datos de los productos están incompletos.')
    if len(set(productos_ids)) != len(productos_ids):
        raise OrderValidationError('Cada producto debe aparecer una sola vez en el pedido.')

    try:
        ids = [int(producto_id) for producto_id in productos_ids]
        cantidades_int = [int(cantidad) for cantidad in cantidades]
    except (TypeError, ValueError):
        raise OrderValidationError('Producto o cantidad inválidos.') from None

    if any(producto_id <= 0 for producto_id in ids):
        raise OrderValidationError('Selecciona productos válidos.')
    if any(cantidad < 1 or cantidad > 100 for cantidad in cantidades_int):
        raise OrderValidationError('Cada cantidad debe estar entre 1 y 100.')
    if any(len(nota) > 255 for nota in notas):
        raise OrderValidationError('Las notas no pueden superar 255 caracteres.')

    productos = Producto.query.filter(
        Producto.id.in_(ids),
        Producto.disponible.is_(True)
    ).all()
    productos_por_id = {producto.id: producto for producto in productos}
    if len(productos_por_id) != len(ids):
        raise OrderValidationError('Uno o más productos ya no están disponibles.')

    pedido = Pedido(tipo=tipo, **pedido_fields)
    for producto_id, cantidad, nota in zip(ids, cantidades_int, notas):
        producto = productos_por_id[producto_id]
        precio = Decimal(producto.precio).quantize(Decimal('0.01'))
        pedido.detalles.append(DetallePedido(
            producto=producto,
            cantidad=cantidad,
            precio_unit=precio,
            subtotal=(precio * cantidad).quantize(Decimal('0.01')),
            nota=nota.strip() or None
        ))
    pedido.calcular_total()
    return pedido
