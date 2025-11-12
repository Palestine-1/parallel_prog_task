import logging

from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

from .config import Config
from .extensions import db, jwt
from .models import AuditLog
from .routes import auth, products, sales, stock, users, reports


def create_app(config_class: type[Config] | None = None) -> Flask:
    """Application factory used by both development and production commands."""

    load_dotenv()

    app = Flask(__name__)
    app.config.from_object(config_class or Config)

    logging.basicConfig(level=getattr(logging, app.config.get("LOG_LEVEL", "INFO")))

    db.init_app(app)
    jwt.init_app(app)
    CORS(app)

    app.register_blueprint(auth.bp)
    app.register_blueprint(products.bp, url_prefix="/api")
    app.register_blueprint(sales.bp, url_prefix="/api")
    app.register_blueprint(stock.bp, url_prefix="/api")
    app.register_blueprint(users.bp, url_prefix="/api")
    app.register_blueprint(reports.bp, url_prefix="/api")

    @app.errorhandler(404)
    def not_found(_: Exception):
        return jsonify({"message": "Resource not found"}), 404

    @app.errorhandler(400)
    def bad_request(error: Exception):
        message = getattr(error, "description", "Invalid request")
        return jsonify({"message": message}), 400

    @app.errorhandler(500)
    def server_error(_: Exception):
        return jsonify({"message": "Internal server error"}), 500

    @app.shell_context_processor
    def shell_context():
        return {"db": db, "AuditLog": AuditLog}

    return app


if __name__ == "__main__":
    application = create_app()
    with application.app_context():
        db.create_all()
    application.run(host="0.0.0.0", port=5000)
