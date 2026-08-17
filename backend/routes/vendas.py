"""Registo de vendas e atualização automática do stock."""
from datetime import date, datetime, timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from models.produto import Produto
from models.venda import ItemVenda, Venda
from utils.db import db

vendas_bp = Blueprint("vendas", __name__, url_prefix="/api/vendas")


def _pagination(query):
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 10, type=int), 1), 100)
    return query.order_by(Venda.criado_em.desc()).paginate(page=page, per_page=per_page, error_out=False)


@vendas_bp.get("/")
@jwt_required()
def listar_vendas():
    query = Venda.query
    cliente = request.args.get("cliente", "").strip()
    if cliente:
        query = query.filter(Venda.cliente.ilike(f"%{cliente}%"))

    inicio = request.args.get("data_inicio")
    fim = request.args.get("data_fim")
    try:
        if inicio:
            query = query.filter(Venda.criado_em >= datetime.fromisoformat(inicio))
        if fim:
            query = query.filter(Venda.criado_em <= datetime.fromisoformat(fim + "T23:59:59"))
    except ValueError:
        return jsonify({"erro": "Datas inválidas. Use YYYY-MM-DD."}), 400

    pagination = _pagination(query)
    return jsonify({
        "vendas": [v.to_dict() for v in pagination.items],
        "total_paginas": pagination.pages,
        "pagina_atual": pagination.page,
        "total_itens": pagination.total,
    })


@vendas_bp.get("/dia")
@jwt_required()
def vendas_do_dia():
    raw_date = request.args.get("data")
    try:
        data_alvo = date.fromisoformat(raw_date) if raw_date else date.today()
    except ValueError:
        return jsonify({"erro": "Formato de data inválido. Use YYYY-MM-DD."}), 400

    vendas = Venda.query.filter(db.func.date(Venda.criado_em) == data_alvo).all()
    return jsonify({
        "data": data_alvo.isoformat(),
        "quantidade": len(vendas),
        "total": round(sum(v.total for v in vendas), 2),
        "vendas": [v.to_dict() for v in vendas],
    })


@vendas_bp.get("/semana")
@jwt_required()
def vendas_semana():
    hoje = date.today()
    resultado = []
    for offset in range(6, -1, -1):
        dia = hoje - timedelta(days=offset)
        total = db.session.query(db.func.sum(Venda.total)).filter(
            db.func.date(Venda.criado_em) == dia
        ).scalar() or 0
        resultado.append({"data": dia.isoformat(), "total": round(float(total), 2)})
    return jsonify(resultado)


@vendas_bp.post("/")
@jwt_required()
def registar_venda():
    data = request.get_json(silent=True) or {}
    itens = data.get("itens")
    if not isinstance(itens, list) or not itens:
        return jsonify({"erro": "A venda deve ter pelo menos um item."}), 400

    venda = Venda(cliente=str(data.get("cliente", "Cliente Avulso")).strip() or "Cliente Avulso")
    db.session.add(venda)
    db.session.flush()

    try:
        for item_data in itens:
            produto_id = item_data.get("produto_id")
            produto = db.session.get(Produto, produto_id)
            if not produto:
                raise LookupError(f"Produto ID {produto_id} não encontrado.")

            qty = int(item_data.get("quantidade", 0))
            if qty <= 0:
                raise ValueError("A quantidade deve ser maior que zero.")
            if produto.quantidade < qty:
                raise ValueError(
                    f"Stock insuficiente para '{produto.nome}'. "
                    f"Disponível: {produto.quantidade}, pedido: {qty}."
                )

            produto.quantidade -= qty
            db.session.add(ItemVenda(
                venda_id=venda.id,
                produto_id=produto.id,
                quantidade=qty,
                preco_unit=produto.preco,
            ))

        db.session.flush()
        venda.calcular_total()
        db.session.commit()
    except (TypeError, ValueError, LookupError) as exc:
        db.session.rollback()
        status = 404 if isinstance(exc, LookupError) else 400
        return jsonify({"erro": str(exc)}), status

    return jsonify(venda.to_dict()), 201


@vendas_bp.get("/<int:venda_id>")
@jwt_required()
def obter_venda(venda_id):
    return jsonify(Venda.query.get_or_404(venda_id).to_dict())
