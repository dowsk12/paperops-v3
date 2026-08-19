"""Geração de relatório Excel do PaperOps sem depender da API HTTP."""
from __future__ import annotations

import os
import smtplib
import sys
from datetime import date, datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

from app import create_app
from models.produto import Produto
from models.ticket import Ticket
from models.venda import Venda

OUTPUT_DIR = ROOT / "automation" / "relatorios"
OUTPUT_DIR.mkdir(exist_ok=True)

COR_HEADER = "1A1A2E"
COR_ALERTA = "E74C3C"
COR_OK = "27AE60"
COR_DESTAQUE = "F39C12"
COR_LINHA = "ECF0F1"


def _fill(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def _font(bold=False, color="000000", size=11) -> Font:
    return Font(bold=bold, color=color, size=size, name="Calibri")


def _border() -> Border:
    side = Side(style="thin", color="BDBDBD")
    return Border(left=side, right=side, top=side, bottom=side)


def _header(ws, row: int, columns: list[str]) -> None:
    for column in columns:
        cell = ws[f"{column}{row}"]
        cell.fill = _fill(COR_HEADER)
        cell.font = _font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = _border()


def gerar_relatorio(data_alvo: date | None = None) -> Path:
    data_alvo = data_alvo or date.today()
    caminho = OUTPUT_DIR / f"relatorio_{data_alvo.isoformat()}.xlsx"

    app = create_app()
    with app.app_context():
        vendas = Venda.query.all()
        vendas = [v for v in vendas if v.criado_em and v.criado_em.date() == data_alvo]
        produtos = Produto.query.order_by(Produto.nome).all()
        tickets = Ticket.query.order_by(Ticket.criado_em.desc()).all()
        alertas = [p for p in produtos if p.alerta_stock]

        wb = Workbook()
        resumo = wb.active
        resumo.title = "Resumo"
        resumo.sheet_view.showGridLines = False
        resumo.column_dimensions["A"].width = 30
        resumo.column_dimensions["B"].width = 20
        resumo.merge_cells("A1:B1")
        resumo["A1"] = f"PaperOps — Relatório Diário | {data_alvo:%d/%m/%Y}"
        resumo["A1"].font = _font(True, "FFFFFF", 14)
        resumo["A1"].fill = _fill(COR_HEADER)
        resumo["A1"].alignment = Alignment(horizontal="center")
        resumo.merge_cells("A2:B2")
        resumo["A2"] = f"Gerado em: {datetime.now():%d/%m/%Y %H:%M:%S}"
        resumo["A2"].alignment = Alignment(horizontal="center")

        kpis = [
            ("Vendas do Dia (€)", round(sum(v.total for v in vendas), 2), None),
            ("Nº de Transações", len(vendas), None),
            ("Total de Produtos", len(produtos), None),
            ("Alertas de Stock", len(alertas), COR_ALERTA if alertas else COR_OK),
            ("Valor Stock (€)", round(sum(p.preco * p.quantidade for p in produtos), 2), None),
            ("Tickets Abertos", sum(t.estado == "aberto" for t in tickets), COR_DESTAQUE),
        ]
        resumo["A4"], resumo["B4"] = "Indicador", "Valor"
        _header(resumo, 4, ["A", "B"])
        for row, (label, value, color) in enumerate(kpis, 5):
            resumo[f"A{row}"], resumo[f"B{row}"] = label, value
            resumo[f"A{row}"].border = resumo[f"B{row}"].border = _border()
            if color:
                resumo[f"B{row}"].fill = _fill(color)
                resumo[f"B{row}"].font = _font(True, "FFFFFF")

        ws = wb.create_sheet("Stock")
        headers = ["ID", "Produto", "Categoria", "Quantidade", "Preço (€)", "Estado"]
        for col, value in enumerate(headers, 1): ws.cell(1, col, value)
        _header(ws, 1, list("ABCDEF"))
        for i, p in enumerate(produtos, 2):
            values = [p.id, p.nome, p.categoria, p.quantidade, p.preco, "BAIXO" if p.alerta_stock else "OK"]
            for col, value in enumerate(values, 1):
                ws.cell(i, col, value).border = _border()
            ws.cell(i, 6).fill = _fill(COR_ALERTA if p.alerta_stock else COR_OK)
            ws.cell(i, 6).font = _font(True, "FFFFFF")
        for col, width in zip("ABCDEF", [8, 30, 18, 14, 14, 14]): ws.column_dimensions[col].width = width

        ws = wb.create_sheet("Vendas")
        headers = ["ID", "Cliente", "Total (€)", "Hora"]
        for col, value in enumerate(headers, 1): ws.cell(1, col, value)
        _header(ws, 1, list("ABCD"))
        for i, v in enumerate(vendas, 2):
            values = [v.id, v.cliente, v.total, v.criado_em.strftime("%H:%M:%S")]
            for col, value in enumerate(values, 1): ws.cell(i, col, value).border = _border()
        for col, width in zip("ABCD", [8, 30, 15, 15]): ws.column_dimensions[col].width = width

        ws = wb.create_sheet("Tickets")
        headers = ["ID", "Título", "Estado", "Prioridade", "Criado Por"]
        for col, value in enumerate(headers, 1): ws.cell(1, col, value)
        _header(ws, 1, list("ABCDE"))
        for i, t in enumerate(tickets, 2):
            values = [t.id, t.titulo, t.estado, t.prioridade, t.criado_por]
            for col, value in enumerate(values, 1): ws.cell(i, col, value).border = _border()
        for col, width in zip("ABCDE", [8, 40, 18, 15, 20]): ws.column_dimensions[col].width = width

        wb.save(caminho)
    print(f"Relatório gerado: {caminho}")
    return caminho


def enviar_email(caminho: Path) -> bool:
    """Envia o relatório por SMTP. Retorna True se enviado, False se desativado."""
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    recipient = os.getenv("REPORT_RECIPIENT", user).strip()
    host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    raw_port = os.getenv("SMTP_PORT", "587").strip()

    if not user or not password or not recipient:
        print("Email não configurado; relatório mantido apenas no disco.")
        return False

    try:
        port = int(raw_port)
    except ValueError as exc:
        raise RuntimeError(f"SMTP_PORT inválida: {raw_port!r}. Use, por exemplo, 587.") from exc

    message = MIMEMultipart()
    message["From"] = user
    message["To"] = recipient
    message["Subject"] = f"PaperOps — Relatório Diário {date.today():%Y-%m-%d}"
    message.attach(MIMEText("Segue o relatório operacional diário em anexo.", "plain", "utf-8"))

    with caminho.open("rb") as file:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(file.read())
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f'attachment; filename="{caminho.name}"')
    message.attach(part)

    try:
        with smtplib.SMTP(host, port, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(user, password)
            server.sendmail(user, [recipient], message.as_string())
    except (OSError, smtplib.SMTPException) as exc:
        raise RuntimeError(
            f"Falha no envio SMTP para {host}:{port}. "
            "Verifique SMTP_HOST/PORT e, no Gmail, use uma App Password."
        ) from exc

    print(f"Email enviado para {recipient}.")
    return True


if __name__ == "__main__":
    raw_date = sys.argv[1] if len(sys.argv) > 1 else None
    target = date.fromisoformat(raw_date) if raw_date else date.today()
    report = gerar_relatorio(target)
    enviar_email(report)
