"""
Script para crear el usuario administrador inicial.
Ejecutar después de crear las tablas. La contraseña se solicita de forma
interactiva; también puede pasarse mediante la variable ADMIN_PASSWORD:

    python database/seed_admin.py
"""
import getpass
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from app.extensions import db
from app.models.administrador import Administrador

app = create_app()
ADMIN_EMAIL = 'admin@polirestaurante.com'


def main():
    password = os.environ.get('ADMIN_PASSWORD')
    if password is None:
        password = getpass.getpass('Contraseña para el administrador: ')
    if not password:
        raise SystemExit('ERROR: La contraseña no puede estar vacía.')

    with app.app_context():
        admin = Administrador.query.filter_by(email=ADMIN_EMAIL).first()
        created = admin is None
        if created:
            admin = Administrador(nombre='Administrador', email=ADMIN_EMAIL)

        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        action = 'creado' if created else 'actualizado'
        print(f'Usuario administrador {action}: {ADMIN_EMAIL}')


if __name__ == '__main__':
    main()
