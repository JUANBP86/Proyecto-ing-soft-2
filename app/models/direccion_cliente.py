from ..extensions import db


class DireccionCliente(db.Model):
    __tablename__ = 'direcciones_clientes'

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(
        db.Integer,
        db.ForeignKey('clientes.id', ondelete='CASCADE'),
        nullable=False
    )
    direccion = db.Column(db.String(255), nullable=False)
    referencia = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    def __repr__(self):
        return f'<DireccionCliente {self.id} cliente#{self.cliente_id}>'
