def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_login_and_me(client, auth_headers):
    response = client.get("/api/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.get_json()["user"]["username"] == "admin"


def test_stock_listing_has_pagination(client, auth_headers):
    response = client.get("/api/produtos/?page=1&per_page=2", headers=auth_headers)
    data = response.get_json()
    assert response.status_code == 200
    assert len(data["produtos"]) == 2
    assert data["total_itens"] == 6


def test_sale_decrements_stock(client, auth_headers):
    response = client.post(
        "/api/vendas/",
        headers=auth_headers,
        json={"cliente": "Teste", "itens": [{"produto_id": 1, "quantidade": 3}]},
    )
    assert response.status_code == 201
    assert response.get_json()["total"] == 37.5

    product = client.get("/api/produtos/1", headers=auth_headers).get_json()
    assert product["quantidade"] == 147


def test_sale_rolls_back_when_stock_is_insufficient(client, auth_headers):
    response = client.post(
        "/api/vendas/",
        headers=auth_headers,
        json={"itens": [{"produto_id": 2, "quantidade": 999}]},
    )
    assert response.status_code == 400
    product = client.get("/api/produtos/2", headers=auth_headers).get_json()
    assert product["quantidade"] == 4


def test_tickets_returns_paginated_object(client, auth_headers):
    create = client.post(
        "/api/tickets/",
        headers=auth_headers,
        json={"titulo": "Erro de teste", "descricao": "Falha simulada", "prioridade": "alta"},
    )
    assert create.status_code == 201
    response = client.get("/api/tickets/", headers=auth_headers)
    data = response.get_json()
    assert response.status_code == 200
    assert isinstance(data["tickets"], list)
    assert data["tickets"][0]["criado_por"] == "admin"


def test_user_permissions_are_separated_from_admin(client, auth_headers):
    # Admin cria um utilizador normal.
    created = client.post(
        "/api/users/",
        headers=auth_headers,
        json={"username": "operador", "password": "operador123", "role": "user"},
    )
    assert created.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={"username": "operador", "password": "operador123"},
    )
    assert login.status_code == 200
    user_headers = {"Authorization": f"Bearer {login.get_json()['access_token']}"}

    me = client.get("/api/auth/me", headers=user_headers)
    assert me.status_code == 200
    assert me.get_json()["role"] == "user"

    # Utilizador pode consultar stock, mas não pode gerir produtos.
    assert client.get("/api/produtos/", headers=user_headers).status_code == 200
    assert client.post(
        "/api/produtos/",
        headers=user_headers,
        json={"nome": "Produto proibido", "preco": 10, "quantidade": 1},
    ).status_code == 403

    # Administração é exclusiva do admin.
    assert client.get("/api/users/", headers=user_headers).status_code == 403

    # Utilizador pode criar ticket, mas não pode alterar o seu estado.
    ticket = client.post(
        "/api/tickets/",
        headers=user_headers,
        json={"titulo": "Pedido do operador", "descricao": "Teste", "prioridade": "media"},
    )
    assert ticket.status_code == 201
    ticket_id = ticket.get_json()["id"]
    assert client.patch(
        f"/api/tickets/{ticket_id}",
        headers=user_headers,
        json={"estado": "resolvido"},
    ).status_code == 403

    # Admin continua com acesso à gestão.
    assert client.patch(
        f"/api/tickets/{ticket_id}",
        headers=auth_headers,
        json={"estado": "resolvido"},
    ).status_code == 200
