"""Administração de utilizadores."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, jwt_required
from models.user import User
from utils.db import db

users_bp = Blueprint("users", __name__, url_prefix="/api/users")

def _admin():
    current_id = get_jwt().get("sub")
    if current_id is None:
        return False
    try:
        user = User.query.get(int(current_id))
    except (TypeError, ValueError):
        return False
    return bool(user and user.role == "admin")

@users_bp.get("/")
@jwt_required()
def listar_utilizadores():
    if not _admin():
        return jsonify({"erro": "Apenas administradores."}), 403
    return jsonify({"utilizadores": [u.to_dict() for u in User.query.order_by(User.username).all()]})

@users_bp.post("/")
@jwt_required()
def criar_utilizador():
    if not _admin():
        return jsonify({"erro": "Apenas administradores."}), 403
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    role = str(data.get("role", "user")).strip()
    if len(username) < 3:
        return jsonify({"erro": "O utilizador deve ter pelo menos 3 caracteres."}), 400
    if len(password) < 6:
        return jsonify({"erro": "A senha deve ter pelo menos 6 caracteres."}), 400
    if role not in {"admin", "user"}:
        return jsonify({"erro": "Perfil inválido."}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"erro": "Esse utilizador já existe."}), 409
    user = User(username=username, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201

@users_bp.patch("/<int:user_id>")
@jwt_required()
def atualizar_utilizador(user_id):
    if not _admin():
        return jsonify({"erro": "Apenas administradores."}), 403
    user = User.query.get_or_404(user_id)
    data = request.get_json(silent=True) or {}
    if "role" in data:
        current_id = int(get_jwt().get("sub"))
        if user_id == current_id:
            return jsonify({"erro": "Não podes alterar o teu próprio perfil. Usa outro administrador."}), 400
        if data["role"] not in {"admin", "user"}:
            return jsonify({"erro": "Perfil inválido."}), 400
        user.role = data["role"]
    if "password" in data:
        password = str(data["password"])
        if len(password) < 6:
            return jsonify({"erro": "A senha deve ter pelo menos 6 caracteres."}), 400
        user.set_password(password)
    db.session.commit()
    return jsonify(user.to_dict())

@users_bp.delete("/<int:user_id>")
@jwt_required()
def eliminar_utilizador(user_id):
    if not _admin():
        return jsonify({"erro": "Apenas administradores."}), 403
    current_id = int(get_jwt().get("sub"))
    if user_id == current_id:
        return jsonify({"erro": "Não podes eliminar a tua própria conta."}), 400
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({"mensagem": "Utilizador eliminado."})
