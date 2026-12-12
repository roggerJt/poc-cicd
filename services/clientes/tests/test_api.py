def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["service"] == "clientes"


def test_ready(client):
    assert client.get("/ready").status_code == 200


def test_crear_y_obtener_cliente(client):
    r = client.post("/api/v1/clientes", json={"nombre": "Ana Pérez", "email": "ana@example.com"})
    assert r.status_code == 201
    cid = r.json()["id"]
    r2 = client.get(f"/api/v1/clientes/{cid}")
    assert r2.status_code == 200
    assert r2.json()["email"] == "ana@example.com"


def test_listar_clientes(client):
    client.post("/api/v1/clientes", json={"nombre": "A", "email": "a@example.com"})
    client.post("/api/v1/clientes", json={"nombre": "B", "email": "b@example.com"})
    r = client.get("/api/v1/clientes")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_email_duplicado_retorna_409(client):
    payload = {"nombre": "Ana", "email": "dup@example.com"}
    assert client.post("/api/v1/clientes", json=payload).status_code == 201
    assert client.post("/api/v1/clientes", json=payload).status_code == 409


def test_validacion_email_invalido(client):
    r = client.post("/api/v1/clientes", json={"nombre": "X", "email": "no-es-email"})
    assert r.status_code == 422


def test_cliente_inexistente_retorna_404(client):
    assert client.get("/api/v1/clientes/9999").status_code == 404


def test_metricas_expuestas(client):
    client.get("/health")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "http_requests_total" in r.text


def test_contrato_openapi(client):
    spec = client.get("/openapi.json").json()
    assert "/api/v1/clientes" in spec["paths"]
    assert "/api/v1/clientes/{cliente_id}" in spec["paths"]
