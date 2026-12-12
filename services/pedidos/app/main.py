"""Microservicio de pedidos - prueba de concepto CI/CD.

Valida la existencia del cliente consultando el servicio clientes a través
del API Gateway (comunicación síncrona REST con tiempo límite).
"""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from app import db
from app.clientes_client import ClientesClient, ClientesNoDisponible
from app.observability import APP_COLOR, APP_VERSION, instrument

SERVICE_NAME = "pedidos"


class PedidoIn(BaseModel):
    cliente_id: int = Field(gt=0)
    descripcion: str = Field(min_length=1, max_length=200)
    valor: float = Field(gt=0)


class PedidoOut(PedidoIn):
    id: int


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Servicio de pedidos", version="1.0.0", lifespan=lifespan)
instrument(app, SERVICE_NAME)


def get_clientes_client() -> ClientesClient:
    return ClientesClient()


@app.get("/health", tags=["operación"])
def health() -> dict:
    return {"status": "ok", "service": SERVICE_NAME, "version": APP_VERSION, "color": APP_COLOR}


@app.get("/ready", tags=["operación"])
def ready() -> dict:
    try:
        with db.connect() as conn:
            conn.execute("SELECT 1")
    except sqlite3.Error as exc:
        raise HTTPException(status_code=503, detail="base de datos no disponible") from exc
    return {"status": "ready"}


@app.get("/api/v1/pedidos", response_model=list[PedidoOut], tags=["pedidos"])
def listar_pedidos() -> list[dict]:
    with db.connect() as conn:
        rows = conn.execute("SELECT id, cliente_id, descripcion, valor FROM pedidos ORDER BY id").fetchall()
    return [dict(r) for r in rows]


@app.post(
    "/api/v1/pedidos",
    response_model=PedidoOut,
    status_code=status.HTTP_201_CREATED,
    tags=["pedidos"],
)
def crear_pedido(pedido: PedidoIn, clientes: ClientesClient = Depends(get_clientes_client)) -> dict:
    try:
        if not clientes.existe(pedido.cliente_id):
            raise HTTPException(status_code=422, detail="el cliente no existe")
    except ClientesNoDisponible as exc:
        raise HTTPException(status_code=503, detail="servicio de clientes no disponible") from exc
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO pedidos (cliente_id, descripcion, valor) VALUES (?, ?, ?)",
            (pedido.cliente_id, pedido.descripcion, pedido.valor),
        )
        nuevo_id = cur.lastrowid
    return {"id": nuevo_id, **pedido.model_dump()}


@app.get("/api/v1/pedidos/{pedido_id}", response_model=PedidoOut, tags=["pedidos"])
def obtener_pedido(pedido_id: int) -> dict:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT id, cliente_id, descripcion, valor FROM pedidos WHERE id = ?", (pedido_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="pedido no encontrado")
    return dict(row)
