import pytest
from fastapi.testclient import TestClient


class FakeClientes:
    """Doble de prueba del servicio clientes."""

    def __init__(self, existentes=(1,), caido=False):
        self.existentes = set(existentes)
        self.caido = caido

    def existe(self, cliente_id: int) -> bool:
        from app.clientes_client import ClientesNoDisponible

        if self.caido:
            raise ClientesNoDisponible("timeout simulado")
        return cliente_id in self.existentes


@pytest.fixture()
def fake_clientes():
    return FakeClientes()


@pytest.fixture()
def client(tmp_path, monkeypatch, fake_clientes):
    monkeypatch.setenv("PEDIDOS_DB_PATH", str(tmp_path / "test.db"))
    from app.main import app, get_clientes_client

    app.dependency_overrides[get_clientes_client] = lambda: fake_clientes
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
