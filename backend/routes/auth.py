"""Autenticação JWT."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import JWTManager, create_access_token, get_jwt, get_jwt_identity, jwt_required

from models.user import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
jwt = JWTManager()


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"erro": "Utilizador e palavra-passe são obrigatórios."}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"erro": "Credenciais inválidas."}), 401

    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role},
    )
    return jsonify(access_token=token, user=user.to_dict())


@auth_bp.get("/me")
@jwt_required()
def me():
    user = User.query.get(int(get_jwt_identity()))
    if not user:
        return jsonify({"erro": "Utilizador não encontrado."}), 404
    return jsonify(user=user.to_dict(), role=user.role)
