# API PaperOps

Base URL local: `http://127.0.0.1:5000/api`

Todas as rotas, exceto `/health` e `/auth/login`, exigem `Authorization: Bearer <token>`.

## Login

`POST /auth/login`

```json
{"username":"admin","password":"adminpass"}
```

## Produtos

`GET /produtos/?page=1&per_page=10&q=papel&alerta=true`

`POST /produtos/` — requer administrador.

```json
{
  "nome": "Resma A4",
  "preco": 12.5,
  "quantidade": 20,
  "categoria": "Papel",
  "stock_minimo": 5
}
```

## Vendas

`POST /vendas/`

```json
{
  "cliente": "Empresa X",
  "itens": [{"produto_id": 1, "quantidade": 3}]
}
```

O backend valida o stock e executa a atualização dentro da mesma transação.

## Tickets

`GET /tickets/?page=1&per_page=10`

`POST /tickets/`

```json
{
  "titulo": "Impressora sem rede",
  "descricao": "A impressora não responde.",
  "prioridade": "alta"
}
```
