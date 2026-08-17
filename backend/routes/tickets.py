"""Rotas de suporte interno / tickets."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from models.ticket import ESTADOS, PRIORIDADES, Ticket
from models.user import User
from utils.db import db

tickets_bp = Blueprint("tickets", __name__, url_prefix="/api/tickets")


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
    return query.order_by(Ticket.criado_em.desc()).paginate(page=page, per_page=per_page, error_out=False)


@tickets_bp.get("/")
@jwt_required()
def listar_tickets():
    query = Ticket.query
    estado = request.args.get("estado")
    prioridade = request.args.get("prioridade")
    search = request.args.get("q", "").strip()

    if estado in ESTADOS:
        query = query.filter_by(estado=estado)
    if prioridade in PRIORIDADES:
        query = query.filter_by(prioridade=prioridade)
    if search:
        query = query.filter(Ticket.titulo.ilike(f"%{search}%") | Ticket.descricao.ilike(f"%{search}%"))

    pagination = _pagination(query)
    return jsonify({
        "tickets": [ticket.to_dict() for ticket in pagination.items],
        "total_paginas": pagination.pages,
        "pagina_atual": pagination.page,
        "total_itens": pagination.total,
    })


@tickets_bp.post("/")
@jwt_required()
def criar_ticket():
    data = request.get_json(silent=True) or {}
    titulo = str(data.get("titulo", "")).strip()
    prioridade = data.get("prioridade", "media")

    if not titulo:
        return jsonify({"erro": "O título é obrigatório."}), 400
    if prioridade not in PRIORIDADES:
        return jsonify({"erro": f"Prioridade inválida. Escolha: {PRIORIDADES}"}), 400

    user = User.query.get(int(get_jwt_identity()))
    ticket = Ticket(
        titulo=titulo,
        descricao=str(data.get("descricao", "")).strip(),
        prioridade=prioridade,
        criado_por=user.username if user else "Anónimo",
    )
    db.session.add(ticket)
    db.session.commit()
    return jsonify(ticket.to_dict()), 201


@tickets_bp.patch("/<int:ticket_id>")
@jwt_required()
def atualizar_ticket(ticket_id):
    # Apenas administradores podem gerir o estado/prioridade dos tickets.
    if not _is_admin():
        return jsonify({"erro": "Apenas administradores podem atualizar tickets."}), 403
    ticket = Ticket.query.get_or_404(ticket_id)
    data = request.get_json(silent=True) or {}

    if "estado" in data:
        if data["estado"] not in ESTADOS:
            return jsonify({"erro": f"Estado inválido. Escolha: {ESTADOS}"}), 400
        ticket.estado = data["estado"]
    if "prioridade" in data:
        if data["prioridade"] not in PRIORIDADES:
            return jsonify({"erro": f"Prioridade inválida. Escolha: {PRIORIDADES}"}), 400
        ticket.prioridade = data["prioridade"]
    if "titulo" in data:
        titulo = str(data["titulo"]).strip()
        if not titulo:
            return jsonify({"erro": "O título não pode ficar vazio."}), 400
        ticket.titulo = titulo
    if "descricao" in data:
        ticket.descricao = str(data["descricao"]).strip()

    db.session.commit()
    return jsonify(ticket.to_dict())


@tickets_bp.delete("/<int:ticket_id>")
@jwt_required()
def eliminar_ticket(ticket_id):
    if not _is_admin():
        return jsonify({"erro": "Apenas administradores podem eliminar tickets."}), 403
    ticket = Ticket.query.get_or_404(ticket_id)
    db.session.delete(ticket)
    db.session.commit()
    return jsonify({"mensagem": f"Ticket #{ticket_id} eliminado."})


@tickets_bp.get("/stats/resumo")
@jwt_required()
def stats_tickets():
    resumo = {estado: Ticket.query.filter_by(estado=estado).count() for estado in ESTADOS}
    resumo["total"] = Ticket.query.count()
    return jsonify(resumo)
