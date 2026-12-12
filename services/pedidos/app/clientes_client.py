"""Cliente HTTP hacia el microservicio clientes, consumido a través del API Gateway."""

import os

import httpx


class ClientesNoDisponible(Exception):
    """El servicio de clientes no respondió dentro del tiempo límite."""


class ClientesClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None, timeout: float = 2.0):
        self.base_url = (base_url or os.getenv("CLIENTES_URL", "http://kong:8000/api/v1/clientes")).rstrip(
            "/"
        )
        self.api_key = api_key if api_key is not None else os.getenv("CLIENTES_API_KEY", "")
        self.timeout = timeout

    def existe(self, cliente_id: int) -> bool:
        headers = {"apikey": self.api_key} if self.api_key else {}
        try:
            r = httpx.get(f"{self.base_url}/{cliente_id}", headers=headers, timeout=self.timeout)
        except httpx.HTTPError as exc:
            raise ClientesNoDisponible(str(exc)) from exc
        if r.status_code == 200:
            return True
        if r.status_code == 404:
            return False
        raise ClientesNoDisponible(f"respuesta inesperada {r.status_code}")
