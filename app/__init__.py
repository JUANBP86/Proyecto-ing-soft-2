from flask import Flask, render_template, request
from decimal import Decimal
from .config import Config
from .extensions import csrf, db, limiter, login_manager


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    @app.template_filter('cop')
    def format_cop(value):
        amount = Decimal(str(value))
        integer_part, decimal_part = format(amount, ',.2f').split('.')
        integer_part = integer_part.replace(',', '.')
        formatted_amount = integer_part
        if decimal_part != '00':
            formatted_amount += f',{decimal_part}'
        return f'$ {formatted_amount} COP'

    # Inicializar extensiones
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.login_view = 'auth.login'

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault(
            'Referrer-Policy', 'strict-origin-when-cross-origin'
        )
        response.headers.setdefault(
            'Permissions-Policy',
            'camera=(), microphone=(), geolocation=()'
        )
        if request.is_secure:
            response.headers.setdefault(
                'Strict-Transport-Security', 'max-age=31536000; includeSubDomains'
            )
        return response

    @app.errorhandler(429)
    def too_many_requests(error):
        response = error.get_response()
        response.set_data(render_template('errors/429.html'))
        response.content_type = 'text/html; charset=utf-8'
        return response

    # Registrar blueprints
    from .routes.auth import auth_bp
    from .routes.mesero import mesero_bp
    from .routes.cocina import cocina_bp
    from .routes.admin import admin_bp
    from .routes.cliente import cliente_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(mesero_bp, url_prefix='/mesero')
    app.register_blueprint(cocina_bp, url_prefix='/cocina')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(cliente_bp, url_prefix='/cliente')

    return app
