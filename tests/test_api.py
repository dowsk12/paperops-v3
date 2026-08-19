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


def _login(client, username, password):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.get_json()['access_token']}"}


def test_user_cannot_admin_stock(client, auth_headers):
    create = client.post(
        "/api/users/",
        headers=auth_headers,
        json={"username": "operador", "password": "operador123", "role": "user"},
    )
    assert create.status_code == 201

    user_headers = _login(client, "operador", "operador123")
    response = client.post(
        "/api/produtos/",
        headers=user_headers,
        json={"nome": "Bloqueado", "preco": 1, "quantidade": 10, "categoria": "Teste", "stock_minimo": 1},
    )
    assert response.status_code == 403


def test_user_cannot_change_ticket_state(client, auth_headers):
    create = client.post(
        "/api/users/",
        headers=auth_headers,
        json={"username": "operador2", "password": "operador123", "role": "user"},
    )
    assert create.status_code == 201
    user_headers = _login(client, "operador2", "operador123")

    ticket = client.post(
        "/api/tickets/",
        headers=user_headers,
        json={"titulo": "Teste de permissões", "prioridade": "media"},
    )
    assert ticket.status_code == 201
    ticket_id = ticket.get_json()["id"]

    response = client.patch(
        f"/api/tickets/{ticket_id}",
        headers=user_headers,
        json={"estado": "resolvido"},
    )
    assert response.status_code == 403
