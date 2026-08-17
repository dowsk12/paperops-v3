# PaperOps

Plataforma web full-stack para gestão operacional: stock, vendas, tickets, dashboard e relatórios automáticos.

## Stack

- Backend: Python + Flask + SQLAlchemy + JWT
- Frontend: HTML + CSS + JavaScript + Chart.js
- Banco: SQLite para desenvolvimento; PostgreSQL opcional para produção
- Automação: openpyxl + schedule
- Qualidade: pytest + Ruff

## Estrutura

```text
paperops/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── models/
│   ├── routes/
│   └── utils/
├── frontend/
│   ├── index.html
│   ├── css/
│   └── js/
├── automation/
│   ├── relatorio_diario.py
│   └── scheduler.py
├── tests/
├── docs/
├── .env.example
├── requirements.txt
└── README.md
```

## Execução rápida — Windows

1. Instale Python 3.11+.
2. Abra o terminal na pasta do projeto.
3. Execute `setup.bat`.
4. Copie `.env.example` para `.env` e altere `JWT_SECRET_KEY` e `ADMIN_PASSWORD`.
5. Execute `run.bat` ou `python backend/app.py`.
6. Abra `http://127.0.0.1:5000`.

Por padrão, o projeto usa SQLite e cria `paperops.db` automaticamente. Não é necessário instalar PostgreSQL para estudar ou demonstrar o projeto.

### PostgreSQL

Para usar PostgreSQL, defina no `.env`:

```env
DATABASE_URL=postgresql+pg8000://postgres:SUA_SENHA@localhost:5432/paperops_db
```

## Credenciais de demonstração

Defina-as no `.env`. O exemplo usa:

```text
Utilizador: admin
Palavra-passe: adminpass
```

**Altere a palavra-passe antes de qualquer uso real.**

## Testes e qualidade

Depois de instalar as dependências:

```bash
python -m pytest -q
ruff check .
ruff format --check .
```

Para corrigir automaticamente problemas simples de lint/formatação:

```bash
ruff check . --fix
ruff format .
```

## Relatório

```bash
python automation/relatorio_diario.py
```

O Excel fica em `automation/relatorios/`.

Para agendar diariamente:

```bash
python automation/scheduler.py
```

## API principal

| Método | Endpoint | Função |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/auth/login` | Login |
| GET | `/api/auth/me` | Utilizador autenticado |
| GET/POST | `/api/produtos/` | Listar/criar produtos |
| GET/PUT/DELETE | `/api/produtos/<id>` | Consultar/editar/remover produto |
| GET | `/api/produtos/resumo/stats` | Indicadores de stock |
| GET/POST | `/api/vendas/` | Listar/registar vendas |
| GET | `/api/vendas/dia` | Vendas do dia |
| GET | `/api/vendas/semana` | Últimos 7 dias |
| GET/POST | `/api/tickets/` | Listar/criar tickets |
| PATCH/DELETE | `/api/tickets/<id>` | Atualizar/remover ticket |
| GET | `/api/tickets/stats/resumo` | Indicadores de tickets |

## Decisões importantes da versão melhorada

- O frontend agora funciona diretamente pelo Flask em `/`, eliminando a necessidade de abrir o HTML manualmente.
- SQLite é o padrão local; PostgreSQL continua disponível por variável de ambiente.
- A automação lê o banco diretamente, em vez de tentar chamar endpoints protegidos por JWT.
- Tickets usam corretamente o objeto paginado devolvido pela API.
- Entradas numéricas são validadas no backend.
- Venda com stock insuficiente faz rollback da transação.
- Criado `tests/` com testes de saúde, autenticação, stock, vendas e tickets.
- Segredos locais não devem ser versionados.

## Próxima evolução recomendada

1. Migrações de banco com Alembic/Flask-Migrate.
2. Gestão de utilizadores e permissões mais granular.
3. Histórico de movimentos de stock.
4. Auditoria de operações.
5. Testes de frontend e CI no GitHub Actions.
6. Docker para ambiente reproduzível.



## Funcionalidades v3

- Dashboard com vendas, stock e alertas.
- Gestão de produtos e stock.
- Registo de vendas com baixa automática do stock e rollback em caso de erro.
- Tickets: criação, prioridade e estado.
- Relatórios: resumo diário, vendas por período e exportação Excel.
- Administração: criação de utilizadores, perfis, alteração de senha e eliminação.
- Autenticação JWT e permissões por perfil.
- SQLite por padrão para desenvolvimento local.


## Perfis e permissões

| Função | Utilizador | Administrador |
|---|---:|---:|
| Dashboard | Sim | Sim |
| Consultar stock | Sim | Sim |
| Criar/editar/eliminar produto | Não | Sim |
| Registar vendas | Sim | Sim |
| Criar/atualizar tickets | Sim | Sim |
| Eliminar tickets | Não | Sim |
| Relatórios/exportação | Sim | Sim |
| Administração de utilizadores | Não | Sim |

A autorização é verificada no backend com o perfil atual guardado na base de dados; esconder a opção na interface não é considerado uma medida de segurança suficiente.
