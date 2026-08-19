"""Relatórios operacionais e exportação Excel."""
from datetime import date, timedelta
from io import BytesIO
from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import jwt_required
from openpyxl import Workbook
from models.produto import Produto
from models.venda import Venda
from models.ticket import Ticket, ESTADOS
from utils.db import db

reports_bp = Blueprint("reports", __name__, url_prefix="/api/relatorios")

@reports_bp.get("/resumo")
@jwt_required()
def resumo():
    raw = request.args.get("data") or date.today().isoformat()
    try:
        alvo = date.fromisoformat(raw)
    except ValueError:
        return jsonify({"erro": "Data inválida. Use YYYY-MM-DD."}), 400
    vendas = Venda.query.filter(db.func.date(Venda.criado_em) == alvo).all()
    stock = Produto.query.all()
    tickets = Ticket.query.all()
    return jsonify({
        "data": alvo.isoformat(),
        "vendas": {"quantidade": len(vendas), "total": round(sum(v.total for v in vendas),2)},
        "stock": {
            "produtos": len(stock),
            "valor": round(sum(p.preco*p.quantidade for p in stock),2),
            "alertas": sum(p.alerta_stock for p in stock),
        },
        "tickets": {"total": len(tickets), **{e: sum(t.estado == e for t in tickets) for e in ESTADOS}},
    })

@reports_bp.get("/vendas")
@jwt_required()
def vendas_periodo():
    inicio_raw = request.args.get("inicio")
    fim_raw = request.args.get("fim")
    try:
        inicio = date.fromisoformat(inicio_raw) if inicio_raw else date.today() - timedelta(days=30)
        fim = date.fromisoformat(fim_raw) if fim_raw else date.today()
    except ValueError:
        return jsonify({"erro": "Datas inválidas."}), 400
    vendas = Venda.query.filter(
        db.func.date(Venda.criado_em) >= inicio,
        db.func.date(Venda.criado_em) <= fim,
    ).order_by(Venda.criado_em.desc()).all()
    return jsonify({"inicio": inicio.isoformat(), "fim": fim.isoformat(), "quantidade": len(vendas),
                    "total": round(sum(v.total for v in vendas),2), "vendas": [v.to_dict() for v in vendas]})

@reports_bp.get("/exportar")
@jwt_required()
def exportar():
    inicio_raw = request.args.get("inicio")
    fim_raw = request.args.get("fim")
    try:
        inicio = date.fromisoformat(inicio_raw) if inicio_raw else date.today() - timedelta(days=30)
        fim = date.fromisoformat(fim_raw) if fim_raw else date.today()
    except ValueError:
        return jsonify({"erro": "Datas inválidas."}), 400
    vendas = Venda.query.filter(db.func.date(Venda.criado_em) >= inicio, db.func.date(Venda.criado_em) <= fim).all()
    produtos = Produto.query.order_by(Produto.nome).all()
    tickets = Ticket.query.order_by(Ticket.criado_em.desc()).all()
    wb = Workbook()
    ws = wb.active; ws.title = "Vendas"
    ws.append(["ID","Cliente","Total","Data"])
    for v in vendas: ws.append([v.id,v.cliente,v.total,v.criado_em.replace(tzinfo=None)])
    ws2 = wb.create_sheet("Stock"); ws2.append(["ID","Produto","Categoria","Preço","Quantidade","Stock mínimo","Alerta"])
    for p in produtos: ws2.append([p.id,p.nome,p.categoria,p.preco,p.quantidade,p.stock_minimo,"SIM" if p.alerta_stock else "NÃO"])
    ws3 = wb.create_sheet("Tickets"); ws3.append(["ID","Título","Estado","Prioridade","Criado por","Data"])
    for t in tickets: ws3.append([t.id,t.titulo,t.estado,t.prioridade,t.criado_por,t.criado_em.replace(tzinfo=None)])
    bio=BytesIO(); wb.save(bio); bio.seek(0)
    return send_file(bio, as_attachment=True, download_name=f"paperops_{inicio}_{fim}.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
