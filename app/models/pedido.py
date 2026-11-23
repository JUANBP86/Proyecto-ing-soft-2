from ..extensions import db
from decimal import Decimal
from datetime import datetime, timezone


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Pedido(db.Model):
    __tablename__ = 'pedidos'

    id            = db.Column(db.Integer, primary_key=True)
    tipo          = db.Column(
        db.Enum(
            'salon', 'para_llevar', 'domicilio',
            native_enum=False,
            create_constraint=True,
            name='ck_pedidos_tipo'
        ),
        nullable=False,
        default='salon'
    )
    estado        = db.Column(
        db.Enum(
            'pendiente', 'en_preparacion', 'listo', 'entregado', 'cancelado',
            native_enum=False,
            create_constraint=True,
            name='ck_pedidos_estado'
        ),
        nullable=False,
        default='pendiente'
    )
    observaciones = db.Column(db.Text)
    total         = db.Column(db.Numeric(10, 2), default=0.00)

    cliente_id    = db.Column(db.Integer, db.ForeignKey('clientes.id'), nullable=True)
    mesero_id     = db.Column(db.Integer, db.ForeignKey('meseros.id'), nullable=True)

    created_at    = db.Column(db.DateTime, default=_utcnow)
    updated_at    = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow)

    detalles      = db.relationship('DetallePedido', backref='pedido', lazy=True, cascade='all, delete-orphan')
    mesas_pedido  = db.relationship('PedidoMesa', back_populates='pedido', cascade='all, delete-orphan')
    domicilio     = db.relationship('Domicilio', back_populates='pedido', uselist=False, cascade='all, delete-orphan')
    pagos         = db.relationship('Pago', back_populates='pedido', cascade='all, delete-orphan')

    def calcular_total(self):
        self.total = sum(
            (Decimal(d.subtotal) for d in self.detalles),
            Decimal('0.00')
        ).quantize(Decimal('0.01'))

    def __repr__(self):
        return f'<Pedido #{self.id} [{self.estado}]>'
