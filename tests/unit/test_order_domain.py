import unittest
from decimal import Decimal

from app.domain.pedidos import (
    OrderValidationError,
    calcular_subtotal,
    validar_lineas_pedido,
)


class OrderDomainTests(unittest.TestCase):
    def test_validates_and_normalizes_order_lines(self):
        self.assertEqual(
            validar_lineas_pedido(['2', '4'], ['1', '3'], ['', 'sin sal']),
            ([2, 4], [1, 3]),
        )

    def test_rejects_duplicate_products_and_out_of_range_quantities(self):
        with self.assertRaisesRegex(OrderValidationError, 'una sola vez'):
            validar_lineas_pedido(['2', '2'], ['1', '1'], ['', ''])
        with self.assertRaisesRegex(OrderValidationError, 'entre 1 y 100'):
            validar_lineas_pedido(['2'], ['101'], [''])

    def test_calculates_cop_subtotals_without_float_rounding(self):
        precio, subtotal = calcular_subtotal(Decimal('1250'), 3)
        self.assertEqual(precio, Decimal('1250.00'))
        self.assertEqual(subtotal, Decimal('3750.00'))


if __name__ == '__main__':
    unittest.main()
