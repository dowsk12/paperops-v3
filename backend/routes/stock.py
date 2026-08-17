"""CRUD de produtos e indicadores de stock."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, jwt_required

from models.produto import Produto
from models.user import User
from utils.db import db

stock_bp = Blueprint("stock", __name__, url_prefix="/api/produtos")


def _is_admin():
    identity = get_jwt().get("sub")
    try:
        user = User.query.get(int(identity))
    except (TypeError, ValueError):
        return False
    return bool(user and user.role == "admin")

def _pagination(query):
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 10, type=int), 1), 100)
    return query.order_by(Produto.nome).paginate(page=page, per_page=per_page, error_out=False)


def _produto_payload(data, produto=None):
    def number(name, default, cast):
        value = data.get(name, default)
        try:
            return cast(value)
        except (TypeError, ValueError):
            raise ValueError(f"{name} deve ser um valor válido.")

    nome = str(data.get("nome", produto.nome if produto else "")).strip()
    if not nome:
        raise ValueError("O nome é obrigatório.")

    preco = number("preco", produto.preco if produto else None, float)
    quantidade = number("quantidade", produto.quantidade if produto else 0, int)
    stock_minimo = number("stock_minimo", produto.stock_minimo if produto else 5, int)
    if preco < 0 or quantidade < 0 or stock_minimo < 0:
        raise ValueError("Preço, quantidade e stock mínimo não podem ser negativos.")

    values = {
        "nome": nome,
        "descricao": str(data.get("descricao", produto.descricao if produto else "")).strip(),
        "preco": preco,
        "quantidade": quantidade,
        "categoria": str(data.get("categoria", produto.categoria if produto else "Geral")).strip() or "Geral",
        "stock_minimo": stock_minimo,
    }
    return values


@stock_bp.get("/")
@jwt_required()
def listar_produtos():
    query = Produto.query
    if request.args.get("alerta", "false").lower() == "true":
        query = query.filter(Produto.quantidade <= Produto.stock_minimo)
    search = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "").strip()
    if search:
        query = query.filter(Produto.nome.ilike(f"%{search}%"))
    if categoria:
        query = query.filter_by(categoria=categoria)

    pagination = _pagination(query)
    return jsonify({
        "produtos": [p.to_dict() for p in pagination.items],
        "total_paginas": pagination.pages,
        "pagina_atual": pagination.page,
        "total_itens": pagination.total,
    })


@stock_bp.get("/<int:produto_id>")
@jwt_required()
def obter_produto(produto_id):
    return jsonify(Produto.query.get_or_404(produto_id).to_dict())


@stock_bp.post("/")
@jwt_required()
def criar_produto():
    if not _is_admin():
        return jsonify({"erro": "Apenas administradores podem criar produtos."}), 403
    try:
        produto = Produto(**_produto_payload(request.get_json(silent=True) or {}))
    except ValueError as exc:
        return jsonify({"erro": str(exc)}), 400
    db.session.add(produto)
    db.session.commit()
    return jsonify(produto.to_dict()), 201


@stock_bp.put("/<int:produto_id>")
@jwt_required()
def atualizar_produto(produto_id):
    if not _is_admin():
        return jsonify({"erro": "Apenas administradores podem atualizar produtos."}), 403
    produto = Produto.query.get_or_404(produto_id)
    try:
        for key, value in _produto_payload(request.get_json(silent=True) or {}, produto).items():
            setattr(produto, key, value)
    except ValueError as exc:
        return jsonify({"erro": str(exc)}), 400
    db.session.commit()
    return jsonify(produto.to_dict())


@stock_bp.delete("/<int:produto_id>")
@jwt_required()
def eliminar_produto(produto_id):
    if not _is_admin():
        return jsonify({"erro": "Apenas administradores podem eliminar produtos."}), 403
    produto = Produto.query.get_or_404(produto_id)
    nome = produto.nome
    db.session.delete(produto)
    db.session.commit()
    return jsonify({"mensagem": f"Produto '{nome}' eliminado com sucesso."})


@stock_bp.get("/resumo/stats")
@jwt_required()
def resumo_stock():
    total_produtos = Produto.query.count()
    alertas = Produto.query.filter(Produto.quantidade <= Produto.stock_minimo).count()
    valor_total = db.session.query(db.func.sum(Produto.preco * Produto.quantidade)).scalar() or 0
    return jsonify({
        "total_produtos": total_produtos,
        "alertas_stock": alertas,
        "valor_total_stock": round(float(valor_total), 2),
    })
