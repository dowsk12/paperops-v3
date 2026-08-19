# Arquitetura do PaperOps

## Fluxo

```text
Browser
   │
   ▼
frontend/index.html + app.js
   │ HTTP/JSON + JWT
   ▼
Flask API
   ├── auth
   ├── stock
   ├── vendas
   └── tickets
   │
   ▼
SQLAlchemy
   │
   ▼
SQLite (local) / PostgreSQL (produção)

automation/
   └── relatório → SQLAlchemy → Excel
```

## Regras

- Rotas HTTP ficam em `backend/routes/`.
- Modelos de persistência ficam em `backend/models/`.
- Configuração fica em `backend/config.py`.
- O frontend não acessa o banco diretamente.
- Relatórios não devem depender de endpoints protegidos por JWT.
- Segredos pertencem ao `.env`, nunca ao Git.
