"""
PaperOps — Instância da Base de Dados (SQLAlchemy)
Importar `db` em qualquer modelo sem circular imports
"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
