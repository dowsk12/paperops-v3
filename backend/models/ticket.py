"""
PaperOps — Modelo: Ticket
Sistema de suporte interno / reporte de problemas
"""
from datetime import datetime, timezone
from utils.db import db


ESTADOS = ("aberto", "em_progresso", "resolvido", "fechado")
PRIORIDADES = ("baixa", "media", "alta", "critica")


class Ticket(db.Model):
    __tablename__ = "tickets"

    id          = db.Column(db.Integer, primary_key=True)
    titulo      = db.Column(db.String(160), nullable=False)
    descricao   = db.Column(db.Text, default="")
    estado      = db.Column(db.String(20), default="aberto")
    prioridade  = db.Column(db.String(20), default="media")
    criado_por  = db.Column(db.String(80), default="Anónimo")
    criado_em   = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    atualizado_em = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self) -> dict:
        return {
            "id":           self.id,
            "titulo":       self.titulo,
            "descricao":    self.descricao,
            "estado":       self.estado,
            "prioridade":   self.prioridade,
            "criado_por":   self.criado_por,
            "criado_em":    self.criado_em.isoformat(),
            "atualizado_em": self.atualizado_em.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Ticket #{self.id} [{self.estado}] {self.titulo[:30]}>"
