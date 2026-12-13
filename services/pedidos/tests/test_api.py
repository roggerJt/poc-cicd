import sqlite3

import pytest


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


def test_registros_de_verificacion_fuera_del_listado(client):
    client.post("/api/v1/pedidos", json={"cliente_id": 1, "descripcion": "Licencia", "valor": 10})
    r = client.post(
        "/api/v1/pedidos",
        json={"cliente_id": 1, "descripcion": "pedido de verificación x1", "valor": 1},
        headers={"X-Verificacion": "1"},
    )
    assert r.status_code == 201
    vid = r.json()["id"]
    assert [p["descripcion"] for p in client.get("/api/v1/pedidos").json()] == ["Licencia"]
    assert len(client.get("/api/v1/pedidos", params={"incluir_verificacion": "true"}).json()) == 2
    assert client.get(f"/api/v1/pedidos/{vid}").status_code == 200


def test_migracion_marca_verificaciones_previas(tmp_path, monkeypatch):
    ruta = tmp_path / "previa.db"
    conn = sqlite3.connect(ruta)
    conn.execute(
        "CREATE TABLE pedidos (id INTEGER PRIMARY KEY AUTOINCREMENT, cliente_id INTEGER NOT NULL,"
        " descripcion TEXT NOT NULL, valor REAL NOT NULL, creado_en TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    conn.executemany(
        "INSERT INTO pedidos (cliente_id, descripcion, valor) VALUES (?, ?, ?)",
        [(1, "Licencia", 10.0), (2, "pedido de verificación ab12", 1.0)],
    )
    conn.commit()
    conn.close()
    monkeypatch.setenv("PEDIDOS_DB_PATH", str(ruta))
    from app import db

    db.init_db()
    db.init_db()  # idempotente
    with db.connect() as c:
        filas = [tuple(f) for f in c.execute("SELECT descripcion, verificacion FROM pedidos ORDER BY id")]
    assert filas == [("Licencia", 0), ("pedido de verificación ab12", 1)]


class _ConexionConcurrente:
    """El otro color agregó la columna entre la consulta y el ALTER TABLE."""

    def __init__(self, error):
        self.error = error

    def execute(self, sql, *_):
        if sql.startswith("PRAGMA"):
            return []
        raise sqlite3.OperationalError(self.error)


def test_migracion_concurrente_y_errores():
    from app import db

    db._migrar_verificacion(_ConexionConcurrente("duplicate column name: verificacion"))
    with pytest.raises(sqlite3.OperationalError):
        db._migrar_verificacion(_ConexionConcurrente("database is locked"))
