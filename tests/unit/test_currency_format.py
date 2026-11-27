import unittest
from decimal import Decimal

from app import create_app


class ColombianPesoFormatTests(unittest.TestCase):
    def test_formats_whole_pesos_with_colombian_thousands_separator(self):
        app = create_app({'TESTING': True})
        with app.app_context():
            formatter = app.jinja_env.filters['cop']
            self.assertEqual(formatter(Decimal('20000.00')), '$ 20.000 COP')

    def test_formats_large_cop_amounts_with_local_grouping(self):
        app = create_app({'TESTING': True})
        with app.app_context():
            formatter = app.jinja_env.filters['cop']
            self.assertEqual(formatter(Decimal('2500000')), '$ 2.500.000 COP')


if __name__ == '__main__':
    unittest.main()
