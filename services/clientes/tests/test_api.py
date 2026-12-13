import sqlite3

import pytest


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


def test_registros_de_verificacion_fuera_del_listado(client):
    client.post("/api/v1/clientes", json={"nombre": "Demo", "email": "demo@example.com"})
    r = client.post(
        "/api/v1/clientes",
        json={"nombre": "Verificación x1", "email": "verificacion-x1@example.com"},
        headers={"X-Verificacion": "1"},
    )
    assert r.status_code == 201
    vid = r.json()["id"]
    assert [c["email"] for c in client.get("/api/v1/clientes").json()] == ["demo@example.com"]
    todos = client.get("/api/v1/clientes", params={"incluir_verificacion": "true"}).json()
    assert len(todos) == 2
    assert client.get(f"/api/v1/clientes/{vid}").status_code == 200


def test_migracion_marca_verificaciones_previas(tmp_path, monkeypatch):
    ruta = tmp_path / "previa.db"
    conn = sqlite3.connect(ruta)
    conn.execute(
        "CREATE TABLE clientes (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL,"
        " email TEXT NOT NULL UNIQUE, creado_en TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    conn.executemany(
        "INSERT INTO clientes (nombre, email) VALUES (?, ?)",
        [("Ana", "ana@example.com"), ("Verificación ab12", "verificacion-ab12@example.com")],
    )
    conn.commit()
    conn.close()
    monkeypatch.setenv("CLIENTES_DB_PATH", str(ruta))
    from app import db

    db.init_db()
    db.init_db()  # idempotente
    with db.connect() as c:
        filas = [tuple(f) for f in c.execute("SELECT nombre, verificacion FROM clientes ORDER BY id")]
    assert filas == [("Ana", 0), ("Verificación ab12", 1)]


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
