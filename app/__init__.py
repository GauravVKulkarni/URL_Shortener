from flask import Flask
from app.config import Config
from app.extensions import db, swagger


def create_app(config_class: type[Config] = Config) -> Flask:
    """Application Factory: constructs, configures, and wires the Flask instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Bind extensions to this specific app instance
    db.init_app(app)
    swagger.init_app(app)

    # Import models inside app context so SQLAlchemy registers their table metadata
    # before `db.create_all()` inspects `Base.metadata`.
    with app.app_context():
        from app.models import url  # noqa: F401
        db.create_all()

    # Register modular route blueprints
    from app.routes.health import health_bp
    from app.routes.urls import urls_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(urls_bp)

    return app
