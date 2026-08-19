"""Entry point e factory da aplicação Flask PaperOps."""
from __future__ import annotations

import os
import sys

# Permite executar: python backend/app.py
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import Config
from utils.db import db
from routes.auth import auth_bp, jwt
from routes.stock import stock_bp
from routes.tickets import tickets_bp
from routes.vendas import vendas_bp
from routes.users import users_bp
from routes.reports import reports_bp


def create_app(config_class=Config) -> Flask:
    frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
    app = Flask(__name__, static_folder=frontend_dir, static_url_path="")
    app.config.from_object(config_class)

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    db.init_app(app)
    jwt.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(stock_bp)
    app.register_blueprint(vendas_bp)
    app.register_blueprint(tickets_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(reports_bp)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "app": "PaperOps", "versao": "3.2.0"})

    @app.get("/")
    def frontend():
        return app.send_static_file("index.html")

    # Importar modelos antes de criar as tabelas.
    with app.app_context():
        from models.produto import Produto  # noqa: F401
        from models.venda import ItemVenda, Venda  # noqa: F401
        from models.ticket import Ticket  # noqa: F401
        from models.user import User  # noqa: F401
        db.create_all()
        if app.config.get("SEED_DEMO"):
            seed_demo()
        seed_admin(app)

    return app


def seed_demo() -> None:
    from models.produto import Produto

    if Produto.query.first():
        return

    db.session.add_all([
        Produto(nome="Resma de Papel A4", preco=12.50, quantidade=150, categoria="Papel", stock_minimo=20),
        Produto(nome="Caneta Esferográfica", preco=1.20, quantidade=4, categoria="Escrita", stock_minimo=10),
        Produto(nome="Pasta de Arquivo", preco=3.80, quantidade=60, categoria="Organização", stock_minimo=10),
        Produto(nome="Toner HP LaserJet", preco=45.00, quantidade=8, categoria="Impressão", stock_minimo=3),
        Produto(nome="Bloco de Notas A5", preco=2.50, quantidade=30, categoria="Papel", stock_minimo=5),
        Produto(nome="Marcador Permanente", preco=1.80, quantidade=3, categoria="Escrita", stock_minimo=5),
    ])
    db.session.commit()


def seed_admin(app: Flask) -> None:
    from models.user import User

    username = app.config["ADMIN_USERNAME"]
    if User.query.filter_by(username=username).first():
        return

    user = User(username=username, role="admin")
    user.set_password(app.config["ADMIN_PASSWORD"])
    db.session.add(user)
    db.session.commit()


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=Config.PORT, debug=Config.DEBUG)
