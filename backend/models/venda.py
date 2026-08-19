"""
PaperOps — Modelos: Venda e ItemVenda
Venda agrupa itens; ItemVenda liga um produto a uma venda
"""
from datetime import datetime, timezone
from utils.db import db


class Venda(db.Model):
    __tablename__ = "vendas"

    id         = db.Column(db.Integer, primary_key=True)
    cliente    = db.Column(db.String(120), default="Cliente Avulso")
    total      = db.Column(db.Float, default=0.0)
    criado_em  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    itens = db.relationship("ItemVenda", back_populates="venda", cascade="all, delete-orphan")

    def calcular_total(self) -> float:
        """Recalcula e persiste o total da venda."""
        self.total = sum(item.subtotal for item in self.itens)
        return self.total

    def to_dict(self) -> dict:
        return {
            "id":        self.id,
            "cliente":   self.cliente,
            "total":     self.total,
            "itens":     [i.to_dict() for i in self.itens],
            "criado_em": self.criado_em.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Venda #{self.id} total={self.total}>"


class ItemVenda(db.Model):
    __tablename__ = "itens_venda"

    id          = db.Column(db.Integer, primary_key=True)
    venda_id    = db.Column(db.Integer, db.ForeignKey("vendas.id"), nullable=False)
    produto_id  = db.Column(db.Integer, db.ForeignKey("produtos.id"), nullable=False)
    quantidade  = db.Column(db.Integer, nullable=False)
    preco_unit  = db.Column(db.Float, nullable=False)   # snapshot do preço

    venda   = db.relationship("Venda", back_populates="itens")
    produto = db.relationship("Produto", back_populates="itens_venda")

    @property
    def subtotal(self) -> float:
        return self.quantidade * self.preco_unit

    def to_dict(self) -> dict:
        return {
            "id":          self.id,
            "produto_id":  self.produto_id,
            "produto":     self.produto.nome if self.produto else None,
            "quantidade":  self.quantidade,
            "preco_unit":  self.preco_unit,
            "subtotal":    self.subtotal,
        }
