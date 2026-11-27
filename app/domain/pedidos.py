from decimal import Decimal


class OrderValidationError(ValueError):
    pass


def validar_lineas_pedido(productos_ids, cantidades, notas):
    if not productos_ids:
        raise OrderValidationError('Debe agregar al menos un producto al pedido.')
    if len(productos_ids) != len(cantidades) or len(productos_ids) != len(notas):
        raise OrderValidationError('Los datos de los productos están incompletos.')

    try:
        ids = [int(producto_id) for producto_id in productos_ids]
        cantidades_int = [int(cantidad) for cantidad in cantidades]
    except (TypeError, ValueError):
        raise OrderValidationError('Producto o cantidad inválidos.') from None

    if len(set(ids)) != len(ids):
        raise OrderValidationError('Cada producto debe aparecer una sola vez en el pedido.')
    if any(producto_id <= 0 for producto_id in ids):
        raise OrderValidationError('Selecciona productos válidos.')
    if any(cantidad < 1 or cantidad > 100 for cantidad in cantidades_int):
        raise OrderValidationError('Cada cantidad debe estar entre 1 y 100.')
    if any(len(nota) > 255 for nota in notas):
        raise OrderValidationError('Las notas no pueden superar 255 caracteres.')

    return ids, cantidades_int


def calcular_subtotal(precio, cantidad):
    precio_unitario = Decimal(precio).quantize(Decimal('0.01'))
    return precio_unitario, (precio_unitario * cantidad).quantize(Decimal('0.01'))
