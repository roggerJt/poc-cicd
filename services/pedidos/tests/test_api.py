def test_health(client):
    assert client.get("/health").json()["service"] == "pedidos"


def test_ready(client):
    assert client.get("/ready").status_code == 200


def test_crear_pedido_cliente_existente(client):
    r = client.post("/api/v1/pedidos", json={"cliente_id": 1, "descripcion": "Licencia", "valor": 100.5})
    assert r.status_code == 201
    pid = r.json()["id"]
    assert client.get(f"/api/v1/pedidos/{pid}").json()["valor"] == 100.5


def test_crear_pedido_cliente_inexistente_retorna_422(client):
    r = client.post("/api/v1/pedidos", json={"cliente_id": 99, "descripcion": "X", "valor": 1})
    assert r.status_code == 422


def test_servicio_clientes_caido_retorna_503(client, fake_clientes):
    fake_clientes.caido = True
    r = client.post("/api/v1/pedidos", json={"cliente_id": 1, "descripcion": "X", "valor": 1})
    assert r.status_code == 503


def test_valor_no_positivo_rechazado(client):
    r = client.post("/api/v1/pedidos", json={"cliente_id": 1, "descripcion": "X", "valor": 0})
    assert r.status_code == 422


def test_listar_y_404(client):
    client.post("/api/v1/pedidos", json={"cliente_id": 1, "descripcion": "A", "valor": 2})
    assert len(client.get("/api/v1/pedidos").json()) == 1
    assert client.get("/api/v1/pedidos/999").status_code == 404


def test_metricas_expuestas(client):
    client.get("/health")
    assert "http_request_duration_seconds" in client.get("/metrics").text
