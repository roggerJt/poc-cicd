import httpx
import pytest

from app.clientes_client import ClientesClient, ClientesNoDisponible


class _Resp:
    def __init__(self, code):
        self.status_code = code


def test_existe_200(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp(200))
    assert ClientesClient("http://x", "k").existe(1) is True


def test_existe_404(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp(404))
    assert ClientesClient("http://x", "k").existe(1) is False


def test_respuesta_inesperada(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp(500))
    with pytest.raises(ClientesNoDisponible):
        ClientesClient("http://x", "k").existe(1)


def test_timeout(monkeypatch):
    def _boom(*a, **k):
        raise httpx.ConnectTimeout("timeout")

    monkeypatch.setattr(httpx, "get", _boom)
    with pytest.raises(ClientesNoDisponible):
        ClientesClient("http://x", "").existe(1)


def test_envia_api_key(monkeypatch):
    capturado = {}

    def _get(url, headers, timeout):
        capturado.update(url=url, headers=headers, timeout=timeout)
        return _Resp(200)

    monkeypatch.setattr(httpx, "get", _get)
    ClientesClient("http://gw/api/v1/clientes/", "secreta").existe(7)
    assert capturado["url"] == "http://gw/api/v1/clientes/7"
    assert capturado["headers"] == {"apikey": "secreta"}
