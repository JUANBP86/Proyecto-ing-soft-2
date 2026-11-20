import unittest
from decimal import Decimal
import re

from app import create_app
from app.extensions import db
from app.models.administrador import Administrador
from app.models.categoria import Categoria
from app.models.cliente import Cliente
from app.models.cocina import Cocina
from app.models.mesa import Mesa
from app.models.mesero import Mesero
from app.models.pedido import Pedido
from app.models.producto import Producto


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            'TESTING': True,
            'WTF_CSRF_ENABLED': False,
            'SECRET_KEY': 'test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://'
        })
        with self.app.app_context():
            db.drop_all()
            db.create_all()
            categoria = Categoria(nombre='Bebidas')
            db.session.add(categoria)
            db.session.flush()
            db.session.add_all([
                Producto(
                    nombre='Agua',
                    precio=Decimal('2.50'),
                    disponible=True,
                    categoria_id=categoria.id
                ),
                Producto(
                    nombre='Jugo',
                    precio=Decimal('3.00'),
                    disponible=True,
                    categoria_id=categoria.id
                ),
                Producto(
                    nombre='Agotado',
                    precio=Decimal('5.00'),
                    disponible=False,
                    categoria_id=categoria.id
                ),
                Mesa(numero=1, capacidad=4, estado='disponible')
            ])
            db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def crear_usuario(self, modelo, email):
        with self.app.app_context():
            usuario = modelo(nombre='Usuario de prueba', email=email)
            usuario.set_password('contrasena-segura')
            db.session.add(usuario)
            db.session.commit()
            return usuario.id

    def login(self, client, email):
        return client.post('/login', data={
            'email': email,
            'password': 'contrasena-segura'
        }, follow_redirects=True)

    def crear_pedido_cliente(self, client):
        return client.post('/cliente/menu', data={
            'direccion': 'Calle 10 # 5-20',
            'referencia': 'Casa azul',
            'metodo': 'efectivo',
            'producto_id': ['1', '2'],
            'cantidad': ['2', '1'],
            'nota': ['', 'sin hielo'],
            'observaciones': ''
        })

    def test_customer_can_register_order_and_see_history(self):
        self.assertEqual(self.client.get('/registro').status_code, 200)
        response = self.client.post('/registro', data={
            'nombre': 'Cliente Uno',
            'email': 'cliente@example.com',
            'telefono': '3001234567',
            'password': 'contrasena-segura'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Men\xc3\xba', response.data)
        self.assertEqual(self.crear_pedido_cliente(self.client).status_code, 302)

        with self.app.app_context():
            pedido = Pedido.query.one()
            pedido_id = pedido.id
            self.assertEqual(pedido.total, Decimal('8.00'))
            detalle_jugo = next(
                detalle for detalle in pedido.detalles
                if detalle.producto.nombre == 'Jugo'
            )
            self.assertEqual(detalle_jugo.nota, 'sin hielo')
            self.assertEqual(pedido.domicilio.direccion, 'Calle 10 # 5-20')
            self.assertEqual(pedido.pagos[0].estado, 'pendiente')
        self.assertEqual(self.client.get('/cliente/pedidos').status_code, 200)
        self.assertEqual(
            self.client.get(f'/cliente/pedido/{pedido_id}').status_code,
            200
        )

    def test_order_rejects_unavailable_product_and_mismatched_lines(self):
        self.crear_usuario(Cliente, 'cliente@example.com')
        self.login(self.client, 'cliente@example.com')

        response = self.client.post('/cliente/menu', data={
            'direccion': 'Calle 10',
            'metodo': 'efectivo',
            'producto_id': ['3'],
            'cantidad': ['1'],
            'nota': ['']
        }, follow_redirects=True)
        self.assertIn(b'ya no est', response.data)
        with self.app.app_context():
            self.assertEqual(Pedido.query.count(), 0)

        self.client.post('/cliente/menu', data={
            'direccion': 'Calle 10',
            'metodo': 'efectivo',
            'producto_id': ['1', '2'],
            'cantidad': ['1'],
            'nota': ['']
        })
        with self.app.app_context():
            self.assertEqual(Pedido.query.count(), 0)

    def test_customer_cannot_read_another_customers_order(self):
        self.crear_usuario(Cliente, 'cliente@example.com')
        self.login(self.client, 'cliente@example.com')
        self.crear_pedido_cliente(self.client)
        with self.app.app_context():
            pedido_id = Pedido.query.one().id

        otro_cliente = self.app.test_client()
        segundo_cliente = self.crear_usuario(Cliente, 'otro@example.com')
        respuesta_login = self.login(otro_cliente, 'otro@example.com')
        self.assertNotIn(b'Credenciales incorrectas', respuesta_login.data)
        with otro_cliente.session_transaction() as session:
            self.assertEqual(session.get('_user_id'), f'cliente:{segundo_cliente}')
        self.assertEqual(
            otro_cliente.get(f'/cliente/pedido/{pedido_id}').status_code,
            404
        )

    def test_customer_order_moves_through_kitchen_delivery_and_payment(self):
        self.crear_usuario(Cliente, 'cliente@example.com')
        self.login(self.client, 'cliente@example.com')
        self.crear_pedido_cliente(self.client)
        with self.app.app_context():
            pedido_id = Pedido.query.one().id

        self.crear_usuario(Cocina, 'cocina@example.com')
        cocina = self.app.test_client()
        self.login(cocina, 'cocina@example.com')
        self.assertEqual(cocina.get('/cocina/').status_code, 200)
        cocina.post(f'/cocina/pedido/{pedido_id}/estado', data={
            'estado': 'en_preparacion'
        })
        cocina.post(f'/cocina/pedido/{pedido_id}/estado', data={
            'estado': 'listo'
        })
        with self.app.app_context():
            self.assertEqual(db.session.get(Pedido, pedido_id).estado, 'listo')

        self.crear_usuario(Mesero, 'mesero@example.com')
        mesero = self.app.test_client()
        self.login(mesero, 'mesero@example.com')
        self.assertEqual(mesero.get('/mesero/').status_code, 200)
        self.assertEqual(
            mesero.get(f'/mesero/pedido/{pedido_id}').status_code,
            200
        )
        mesero.post(f'/mesero/pedido/{pedido_id}/pago', data={
            'metodo': 'efectivo',
            'estado': 'pagado'
        })
        mesero.post(f'/mesero/pedido/{pedido_id}/domicilio/en-ruta')
        mesero.post(f'/mesero/pedido/{pedido_id}/entregar')

        with self.app.app_context():
            pedido_actual = db.session.get(Pedido, pedido_id)
            self.assertEqual(pedido_actual.estado, 'entregado')
            self.assertEqual(pedido_actual.domicilio.estado, 'entregado')
            self.assertEqual(pedido_actual.pagos[0].estado, 'pagado')
            self.assertEqual(pedido_actual.mesero_id, 1)

    def test_role_specific_session_ids_handle_same_numeric_user_id(self):
        self.crear_usuario(Administrador, 'admin@example.com')
        self.crear_usuario(Cliente, 'cliente@example.com')

        administrador = self.app.test_client()
        self.login(administrador, 'admin@example.com')
        self.assertEqual(administrador.get('/admin/').status_code, 200)

        cliente = self.app.test_client()
        self.login(cliente, 'cliente@example.com')
        self.assertEqual(cliente.get('/cliente/menu').status_code, 200)

    def test_post_requests_require_csrf_token(self):
        self.app.config['WTF_CSRF_ENABLED'] = True
        response = self.client.get('/registro')
        self.assertIn(b'name="csrf_token"', response.data)
        csrf_token = re.search(
            rb'name="csrf_token" value="([^"]+)"',
            response.data
        ).group(1).decode()
        response = self.client.post('/registro', data={
            'csrf_token': csrf_token,
            'nombre': 'Cliente',
            'email': 'cliente@example.com',
            'password': 'contrasena-segura'
        })
        self.assertEqual(response.status_code, 302)

        cliente_sin_token = self.app.test_client()
        response = cliente_sin_token.post('/registro', data={
            'nombre': 'Cliente',
            'email': 'otro@example.com',
            'password': 'contrasena-segura'
        })
        self.assertEqual(response.status_code, 400)

    def test_admin_can_create_and_disable_product(self):
        self.crear_usuario(Administrador, 'admin@example.com')
        self.login(self.client, 'admin@example.com')
        self.assertEqual(self.client.get('/admin/usuarios/nuevo').status_code, 200)
        self.assertEqual(self.client.get('/admin/productos/nuevo').status_code, 200)
        self.assertEqual(self.client.get('/admin/productos').status_code, 200)

        response = self.client.post('/admin/productos/nuevo', data={
            'nombre': 'Limonada',
            'descripcion': 'Natural',
            'precio': '4.25',
            'categoria_id': '1',
            'disponible': 'on'
        })
        self.assertEqual(response.status_code, 302)

        with self.app.app_context():
            producto = Producto.query.filter_by(nombre='Limonada').one()
            producto_id = producto.id
            self.assertTrue(producto.disponible)

        self.client.post(f'/admin/productos/{producto_id}/disponibilidad')
        with self.app.app_context():
            self.assertFalse(db.session.get(Producto, producto_id).disponible)

    def test_staff_order_requires_available_products_and_assigns_table(self):
        self.crear_usuario(Mesero, 'mesero@example.com')
        self.login(self.client, 'mesero@example.com')
        self.assertEqual(self.client.get('/mesero/nuevo-pedido').status_code, 200)

        bad_response = self.client.post('/mesero/nuevo-pedido', data={
            'tipo': 'salon',
            'mesa_id': '1',
            'producto_id': ['3'],
            'cantidad': ['1'],
            'nota': ['']
        }, follow_redirects=True)
        self.assertIn(b'ya no est', bad_response.data)
        with self.app.app_context():
            self.assertEqual(Pedido.query.count(), 0)

        self.client.post('/mesero/nuevo-pedido', data={
            'tipo': 'salon',
            'mesa_id': '1',
            'producto_id': ['1'],
            'cantidad': ['2'],
            'nota': ['']
        })
        with self.app.app_context():
            pedido = Pedido.query.one()
            self.assertEqual(pedido.total, Decimal('5.00'))
            self.assertEqual(pedido.mesas_pedido[0].mesa.estado, 'ocupada')


if __name__ == '__main__':
    unittest.main()
