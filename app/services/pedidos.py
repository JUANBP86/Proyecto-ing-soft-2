from ..domain.pedidos import (
    OrderValidationError,
    calcular_subtotal,
    validar_lineas_pedido,
)
from ..models.detalle_pedido import DetallePedido
from ..models.pedido import Pedido
from ..models.producto import Producto


def build_order(tipo, productos_ids, cantidades, notas, **pedido_fields):
    ids, cantidades_int = validar_lineas_pedido(
        productos_ids, cantidades, notas
    )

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
        precio, subtotal = calcular_subtotal(producto.precio, cantidad)
        pedido.detalles.append(DetallePedido(
            producto=producto,
            cantidad=cantidad,
            precio_unit=precio,
            subtotal=subtotal,
            nota=nota.strip() or None
        ))
    pedido.calcular_total()
    return pedido
