"""
PaperOps — Modelo: Produto
Representa um item no stock da empresa
"""
from datetime import datetime, timezone
from utils.db import db


class Produto(db.Model):
    __tablename__ = "produtos"

    id           = db.Column(db.Integer, primary_key=True)
    nome         = db.Column(db.String(120), nullable=False)
    descricao    = db.Column(db.Text, default="")
    preco        = db.Column(db.Float, nullable=False)
    quantidade   = db.Column(db.Integer, default=0)
    categoria    = db.Column(db.String(60), default="Geral")
    stock_minimo = db.Column(db.Integer, default=5)
    criado_em    = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    atualizado_em = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relação com vendas (itens de venda)
    itens_venda = db.relationship("ItemVenda", back_populates="produto")

    # ── Propriedade calculada ─────────────────────────────
    @property
    def alerta_stock(self) -> bool:
        """True se o stock estiver abaixo do mínimo configurado."""
        return self.quantidade <= self.stock_minimo

    # ── Serialização ─────────────────────────────────────
    def to_dict(self) -> dict:
        return {
            "id":           self.id,
            "nome":         self.nome,
            "descricao":    self.descricao,
            "preco":        self.preco,
            "quantidade":   self.quantidade,
            "categoria":    self.categoria,
            "stock_minimo": self.stock_minimo,
            "alerta_stock": self.alerta_stock,
            "criado_em":    self.criado_em.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Produto {self.nome} (qty={self.quantidade})>"
