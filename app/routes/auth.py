import re

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from ..extensions import db
from ..models.administrador import Administrador
from ..models.mesero import Mesero
from ..models.cocina import Cocina
from ..models.cliente import Cliente
from ..models.direccion_cliente import DireccionCliente
from ..extensions import limiter

auth_bp = Blueprint('auth', __name__)
USER_MODELS = (Administrador, Mesero, Cocina, Cliente)


def _email_is_valid(email):
    return bool(re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email))


@auth_bp.route('/', methods=['GET', 'POST'])
@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit('5 per minute', methods=['POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        usuario = None
        for model in USER_MODELS:
            usuario = model.query.filter_by(email=email, activo=True).first()
            if usuario:
                break

        if usuario and usuario.check_password(password):
            login_user(usuario)
            flash(f'Bienvenido, {usuario.nombre}!', 'success')
            return redirect(url_for('auth.dashboard'))
        else:
            flash('Credenciales incorrectas.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/registro', methods=['GET', 'POST'])
@limiter.limit('5 per minute', methods=['POST'])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard'))

    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        email = request.form.get('email', '').strip().lower()
        telefono = request.form.get('telefono', '').strip()
        direccion = request.form.get('direccion', '').strip()
        referencia = request.form.get('referencia', '').strip()
        password = request.form.get('password', '')

        if not nombre or len(nombre) > 100:
            flash('Ingresa un nombre válido (máximo 100 caracteres).', 'danger')
        elif not _email_is_valid(email) or len(email) > 120:
            flash('Ingresa un correo electrónico válido.', 'danger')
        elif any(model.query.filter_by(email=email).first() for model in USER_MODELS):
            flash('Ya existe una cuenta con ese correo.', 'danger')
        elif len(password) < 8:
            flash('La contraseña debe tener al menos 8 caracteres.', 'danger')
        elif len(telefono) > 30:
            flash('El teléfono no puede superar 30 caracteres.', 'danger')
        elif not direccion or len(direccion) > 255:
            flash(
                'Ingresa una dirección de residencia válida (máximo 255 caracteres).',
                'danger'
            )
        elif len(referencia) > 255:
            flash('La referencia no puede superar 255 caracteres.', 'danger')
        else:
            cliente = Cliente(
                nombre=nombre,
                email=email,
                telefono=telefono or None
            )
            cliente.set_password(password)
            cliente.direcciones.append(DireccionCliente(
                direccion=direccion,
                referencia=referencia or None
            ))
            db.session.add(cliente)
            db.session.commit()
            login_user(cliente)
            flash('Cuenta creada. Ya puedes consultar el menú y pedir.', 'success')
            return redirect(url_for('cliente.menu'))

    return render_template('auth/registro.html')


@auth_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.rol == 'mesero':
        return redirect(url_for('mesero.index'))
    elif current_user.rol == 'cocina':
        return redirect(url_for('cocina.index'))
    elif current_user.rol == 'admin':
        return redirect(url_for('admin.index'))
    elif current_user.rol == 'cliente':
        return redirect(url_for('cliente.menu'))
    return redirect(url_for('auth.login'))


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada.', 'info')
    return redirect(url_for('auth.login'))
