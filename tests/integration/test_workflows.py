import unittest
from decimal import Decimal
import re

from app import create_app
from app.extensions import db
from app.models.administrador import Administrador
from app.models.categoria import Categoria
from app.models.cliente import Cliente
from app.models.cocina import Cocina
from app.models.direccion_cliente import DireccionCliente
from app.models.domicilio import Domicilio
from app.models.mesa import Mesa
from app.models.mesero import Mesero
from app.models.pedido import Pedido
from app.models.pedido_mesa import PedidoMesa
from app.models.pago import Pago
from app.models.producto import Producto


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            'TESTING': True,
            'WTF_CSRF_ENABLED': False,
            'SECRET_KEY': 'test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'RATELIMIT_ENABLED': False,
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
                    precio=Decimal('3000.00'),
                    disponible=True,
                    categoria_id=categoria.id
                ),
                Producto(
                    nombre='Jugo',
                    precio=Decimal('6000.00'),
                    disponible=True,
                    categoria_id=categoria.id
                ),
                Producto(
                    nombre='Agotado',
                    precio=Decimal('5000.00'),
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
            db.engine.dispose()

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
            'direccion': 'Calle 10 # 5-20',
            'referencia': 'Casa azul',
            'password': 'contrasena-segura'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Men\xc3\xba', response.data)
        self.assertEqual(self.crear_pedido_cliente(self.client).status_code, 302)

        with self.app.app_context():
            pedido = Pedido.query.one()
            pedido_id = pedido.id
            self.assertEqual(pedido.total, Decimal('12000.00'))
            detalle_jugo = next(
                detalle for detalle in pedido.detalles
                if detalle.producto.nombre == 'Jugo'
            )
            self.assertEqual(detalle_jugo.nota, 'sin hielo')
            self.assertEqual(pedido.domicilio.direccion, 'Calle 10 # 5-20')
            self.assertEqual(pedido.pagos[0].estado, 'pendiente')
            self.assertEqual(
                DireccionCliente.query.filter_by(cliente_id=pedido.cliente_id).count(),
                1
            )
        self.assertEqual(self.client.get('/cliente/pedidos').status_code, 200)
        self.assertEqual(
            self.client.get(f'/cliente/pedido/{pedido_id}').status_code,
            200
        )

    def test_registration_requires_a_residential_address(self):
        response = self.client.post('/registro', data={
            'nombre': 'Cliente Sin Dirección',
            'email': 'sin-direccion@example.com',
            'password': 'contrasena-segura'
        }, follow_redirects=True)

        self.assertIn(b'direcci\xc3\xb3n de residencia v\xc3\xa1lida', response.data)
        with self.app.app_context():
            self.assertIsNone(
                Cliente.query.filter_by(email='sin-direccion@example.com').first()
            )

    def test_customer_can_manage_addresses_and_order_to_a_saved_one(self):
        self.crear_usuario(Cliente, 'cliente@example.com')
        self.login(self.client, 'cliente@example.com')

        self.assertEqual(self.client.get('/cliente/direcciones').status_code, 200)
        self.client.post('/cliente/direcciones', data={
            'direccion': 'Calle 10 # 5-20',
            'referencia': 'Casa azul'
        })
        self.client.post('/cliente/direcciones', data={
            'direccion': 'Carrera 7 # 20-30',
            'referencia': 'Oficina'
        })

        with self.app.app_context():
            direcciones = DireccionCliente.query.order_by(
                DireccionCliente.id
            ).all()
            self.assertEqual(len(direcciones), 2)
            direccion_id = direcciones[0].id

        menu_response = self.client.get('/cliente/menu')
        self.assertIn(b'Calle 10 # 5-20', menu_response.data)
        self.assertIn(b'Carrera 7 # 20-30', menu_response.data)

        response = self.client.post('/cliente/menu', data={
            'direccion_guardada_id': str(direccion_id),
            'metodo': 'efectivo',
            'producto_id': ['1'],
            'cantidad': ['1'],
            'nota': ['']
        })
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            domicilio = Domicilio.query.one()
            self.assertEqual(domicilio.direccion, 'Calle 10 # 5-20')
            self.assertEqual(domicilio.referencia, 'Casa azul')

        otro_cliente = self.app.test_client()
        self.crear_usuario(Cliente, 'otro@example.com')
        self.login(otro_cliente, 'otro@example.com')
        response = otro_cliente.post(
            f'/cliente/direcciones/{direccion_id}/eliminar'
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.post(
            f'/cliente/direcciones/{direccion_id}/eliminar',
            follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertIsNone(db.session.get(DireccionCliente, direccion_id))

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
        detalle_cliente = self.client.get(f'/cliente/pedido/{pedido_id}')
        self.assertIn(b'Pago confirmado', detalle_cliente.data)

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
            'direccion': 'Calle 10',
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

        precio_decimal = self.client.post(
            '/admin/productos/nuevo',
            data={
                'nombre': 'Producto con centavos',
                'precio': '4250.50',
                'categoria_id': '1',
                'disponible': 'on',
            },
            follow_redirects=True,
        )
        self.assertIn(
            b'valor entero positivo en pesos colombianos',
            precio_decimal.data,
        )

        response = self.client.post('/admin/productos/nuevo', data={
            'nombre': 'Limonada',
            'descripcion': 'Natural',
            'precio': '4250',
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

    def test_admin_can_edit_and_safely_delete_products(self):
        self.crear_usuario(Administrador, 'admin@example.com')
        self.login(self.client, 'admin@example.com')

        with self.app.app_context():
            producto_id = Producto.query.filter_by(nombre='Agua').one().id
        response = self.client.post(f'/admin/productos/{producto_id}/editar', data={
            'nombre': 'Agua mineral',
            'descripcion': 'Sin gas',
            'precio': '2750',
            'categoria_id': '1',
            'disponible': 'on',
        })
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            producto = db.session.get(Producto, producto_id)
            self.assertEqual(producto.nombre, 'Agua mineral')
            self.assertEqual(producto.precio, Decimal('2750.00'))

        self.crear_usuario(Cliente, 'cliente@example.com')
        cliente = self.app.test_client()
        self.login(cliente, 'cliente@example.com')
        self.crear_pedido_cliente(cliente)
        with self.app.app_context():
            producto_usado_id = Producto.query.filter_by(nombre='Jugo').one().id
            producto_libre_id = Producto.query.filter_by(nombre='Agotado').one().id

        self.client.post(f'/admin/productos/{producto_usado_id}/eliminar')
        self.client.post(f'/admin/productos/{producto_libre_id}/eliminar')
        with self.app.app_context():
            self.assertFalse(db.session.get(Producto, producto_usado_id).disponible)
            self.assertIsNone(db.session.get(Producto, producto_libre_id))

    def test_admin_can_edit_and_deactivate_users_without_deleting_history(self):
        self.crear_usuario(Administrador, 'admin@example.com')
        self.crear_usuario(Mesero, 'mesero@example.com')
        self.login(self.client, 'admin@example.com')
        with self.app.app_context():
            usuario_id = Mesero.query.one().id

        response = self.client.post(
            f'/admin/usuarios/mesero/{usuario_id}/editar',
            data={
                'nombre': 'Mesero actualizado',
                'email': 'mesero.nuevo@example.com',
                'password': '',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.client.post(f'/admin/usuarios/mesero/{usuario_id}/estado')
        with self.app.app_context():
            usuario = db.session.get(Mesero, usuario_id)
            self.assertEqual(usuario.nombre, 'Mesero actualizado')
            self.assertEqual(usuario.email, 'mesero.nuevo@example.com')
            self.assertFalse(usuario.activo)

        with self.client.session_transaction() as session:
            admin_id = session['_user_id'].split(':', 1)[1]
        self.client.post(f'/admin/usuarios/admin/{admin_id}/estado')
        with self.app.app_context():
            self.assertTrue(db.session.get(Administrador, int(admin_id)).activo)

    def test_admin_reports_filter_orders_and_confirmed_revenue(self):
        self.crear_usuario(Cliente, 'cliente@example.com')
        cliente = self.app.test_client()
        self.login(cliente, 'cliente@example.com')
        self.crear_pedido_cliente(cliente)
        with self.app.app_context():
            pago = Pago.query.one()
            pago.estado = 'pagado'
            db.session.commit()

        self.crear_usuario(Administrador, 'admin@example.com')
        self.login(self.client, 'admin@example.com')
        response = self.client.get('/admin/reportes')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'$ 12.000 COP', response.data)
        self.assertIn(b'<td>#1</td>', response.data)
        self.assertEqual(self.client.get(
            '/admin/reportes?desde=2020-01-01&hasta=2020-01-02'
        ).status_code, 200)

    def test_admin_product_and_user_lists_are_paginated(self):
        self.crear_usuario(Administrador, 'admin@example.com')
        self.login(self.client, 'admin@example.com')
        with self.app.app_context():
            categoria = Categoria.query.one()
            db.session.add_all([
                Producto(
                    nombre=f'Producto {indice:02}',
                    precio=Decimal('1000.00'),
                    categoria_id=categoria.id,
                )
                for indice in range(25)
            ])
            for indice in range(21):
                usuario = Mesero(
                    nombre=f'Mesero {indice}',
                    email=f'mesero{indice}@example.com',
                )
                usuario.set_password('contrasena-segura')
                db.session.add(usuario)
            cliente = Cliente(
                nombre='Cliente con historial',
                email='historial@example.com',
            )
            cliente.set_password('contrasena-segura')
            db.session.add(cliente)
            db.session.flush()
            db.session.add_all([
                Pedido(tipo='para_llevar', cliente_id=cliente.id)
                for _ in range(21)
            ])
            db.session.commit()

        productos = self.client.get('/admin/productos?page=2')
        usuarios = self.client.get('/admin/usuarios?page=2')
        cliente_client = self.app.test_client()
        self.login(cliente_client, 'historial@example.com')
        pedidos = cliente_client.get('/cliente/pedidos?page=2')
        self.assertEqual(productos.status_code, 200)
        self.assertIn(b'Producto 24', productos.data)
        self.assertEqual(usuarios.status_code, 200)
        self.assertIn('Página 2 de 2'.encode('utf-8'), usuarios.data)
        self.assertEqual(pedidos.status_code, 200)
        self.assertIn('Página 2 de 2'.encode('utf-8'), pedidos.data)

    def test_security_headers_and_login_rate_limit(self):
        response = self.client.get('/login')
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
        self.assertIn('strict-origin', response.headers['Referrer-Policy'])

        rate_limited_app = create_app({
            'TESTING': True,
            'WTF_CSRF_ENABLED': False,
            'SECRET_KEY': 'test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'RATELIMIT_ENABLED': True,
            'RATELIMIT_STORAGE_URI': 'memory://',
        })
        with rate_limited_app.app_context():
            db.create_all()
        rate_limited_client = rate_limited_app.test_client()
        response = None
        for _ in range(6):
            response = rate_limited_client.get('/login')
            self.assertEqual(response.status_code, 200)
        for _ in range(6):
            response = rate_limited_client.post('/login', data={
                'email': 'invalid@example.com',
                'password': 'incorrecta',
            })
        self.assertEqual(response.status_code, 429)
        self.assertIn('Demasiadas solicitudes'.encode('utf-8'), response.data)
        with rate_limited_app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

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
            self.assertEqual(pedido.total, Decimal('6000.00'))
            self.assertEqual(pedido.mesas_pedido[0].mesa.estado, 'ocupada')


    def test_mesero_can_cancel_pending_order(self):
        self.crear_usuario(Mesero, 'mesero@example.com')
        self.login(self.client, 'mesero@example.com')

        # Create a salon order at Mesa 1
        response = self.client.post('/mesero/nuevo-pedido', data={
            'tipo': 'salon',
            'mesa_id': '1',
            'producto_id': ['1'],
            'cantidad': ['1'],
            'nota': ['']
        })
        self.assertEqual(response.status_code, 302)

        with self.app.app_context():
            pedido = Pedido.query.one()
            pedido_id = pedido.id
            self.assertEqual(pedido.estado, 'pendiente')
            self.assertEqual(pedido.mesas_pedido[0].mesa.estado, 'ocupada')

        # Cancel the order
        response = self.client.post(f'/mesero/pedido/{pedido_id}/cancelar')
        self.assertEqual(response.status_code, 302)

        with self.app.app_context():
            pedido = db.session.get(Pedido, pedido_id)
            self.assertEqual(pedido.estado, 'cancelado')
            self.assertEqual(pedido.mesas_pedido[0].mesa.estado, 'disponible')

    def test_mesero_cannot_cancel_listo_order(self):
        self.crear_usuario(Cocina, 'cocina@example.com')
        self.crear_usuario(Mesero, 'mesero@example.com')
        self.login(self.client, 'mesero@example.com')

        self.client.post('/mesero/nuevo-pedido', data={
            'tipo': 'salon',
            'mesa_id': '1',
            'producto_id': ['1'],
            'cantidad': ['1'],
            'nota': ['']
        })
        with self.app.app_context():
            pedido = Pedido.query.one()
            pedido_id = pedido.id
            pedido.estado = 'listo'
            db.session.commit()

        response = self.client.post(
            f'/mesero/pedido/{pedido_id}/cancelar',
            follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertEqual(db.session.get(Pedido, pedido_id).estado, 'listo')

    def test_admin_can_cancel_pending_order(self):
        self.crear_usuario(Administrador, 'admin@example.com')
        self.crear_usuario(Mesero, 'mesero@example.com')

        mesero_client = self.app.test_client()
        self.login(mesero_client, 'mesero@example.com')
        mesero_client.post('/mesero/nuevo-pedido', data={
            'tipo': 'salon',
            'mesa_id': '1',
            'producto_id': ['1'],
            'cantidad': ['1'],
            'nota': ['']
        })
        with self.app.app_context():
            pedido_id = Pedido.query.one().id

        self.login(self.client, 'admin@example.com')
        response = self.client.post(f'/admin/pedido/{pedido_id}/cancelar')
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            pedido = db.session.get(Pedido, pedido_id)
            self.assertEqual(pedido.estado, 'cancelado')
            self.assertEqual(pedido.mesas_pedido[0].mesa.estado, 'disponible')

    def test_admin_can_create_edit_delete_mesa(self):
        self.crear_usuario(Administrador, 'admin@example.com')
        self.login(self.client, 'admin@example.com')

        # Create a new mesa
        response = self.client.post('/admin/mesas/nueva', data={
            'numero': '5',
            'capacidad': '6'
        })
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            mesa = Mesa.query.filter_by(numero=5).first()
            self.assertIsNotNone(mesa)
            self.assertEqual(mesa.capacidad, 6)
            mesa_id = mesa.id

        # Duplicate numero is rejected
        response = self.client.post('/admin/mesas/nueva', data={
            'numero': '5',
            'capacidad': '2'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertEqual(Mesa.query.filter_by(numero=5).count(), 1)

        # Zero capacidad is rejected
        response = self.client.post('/admin/mesas/nueva', data={
            'numero': '10',
            'capacidad': '0'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertIsNone(Mesa.query.filter_by(numero=10).first())

        # Edit the mesa
        response = self.client.post(f'/admin/mesas/{mesa_id}/editar', data={
            'nuevo_numero': '5',
            'nueva_capacidad': '8'
        })
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            mesa = db.session.get(Mesa, mesa_id)
            self.assertEqual(mesa.capacidad, 8)

        # Eliminar is blocked when mesa has an active pedido
        self.crear_usuario(Mesero, 'mesero@example.com')
        mesero_client = self.app.test_client()
        self.login(mesero_client, 'mesero@example.com')
        mesero_client.post('/mesero/nuevo-pedido', data={
            'tipo': 'salon',
            'mesa_id': '1',
            'producto_id': ['1'],
            'cantidad': ['1'],
            'nota': ['']
        })
        with self.app.app_context():
            pedido = Pedido.query.one()
            pedido_id = pedido.id
            mesa1 = Mesa.query.filter_by(numero=1).first()
            mesa1_id = mesa1.id

        response = self.client.post(f'/admin/mesas/{mesa1_id}/eliminar',
                                    follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(Mesa, mesa1_id))

        # Delete the new mesa (no active orders)
        response = self.client.post(f'/admin/mesas/{mesa_id}/eliminar')
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Mesa, mesa_id))


if __name__ == '__main__':
    unittest.main()
