from flask import Flask
from .config import Config
from .extensions import csrf, db, login_manager


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    # Inicializar extensiones
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = 'auth.login'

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
