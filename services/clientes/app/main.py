"""Microservicio de clientes - prueba de concepto CI/CD.

Contrato publicado en /openapi.json (OpenAPI 3.1) y expuesto a través del
API Gateway bajo /api/v1/clientes.
"""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from app import db
from app.observability import APP_COLOR, APP_VERSION, instrument

SERVICE_NAME = "clientes"


class ClienteIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)


class ClienteOut(ClienteIn):
    id: int


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Servicio de clientes", version="1.0.0", lifespan=lifespan)
instrument(app, SERVICE_NAME)


def es_verificacion(x_verificacion: str | None = Header(default=None)) -> bool:
    """Los registros de las verificaciones de despliegue llegan con X-Verificacion: 1."""
    return x_verificacion == "1"


@app.get("/health", tags=["operación"])
def health() -> dict:
    """Liveness: el proceso responde."""
    return {"status": "ok", "service": SERVICE_NAME, "version": APP_VERSION, "color": APP_COLOR}


@app.get("/ready", tags=["operación"])
def ready() -> dict:
    """Readiness: la base de datos del servicio es accesible."""
    try:
        with db.connect() as conn:
            conn.execute("SELECT 1")
    except sqlite3.Error as exc:
        raise HTTPException(status_code=503, detail="base de datos no disponible") from exc
    return {"status": "ready"}


@app.get("/api/v1/clientes", response_model=list[ClienteOut], tags=["clientes"])
def listar_clientes(incluir_verificacion: bool = False) -> list[dict]:
    """Sin los registros de verificación, salvo que se pidan con incluir_verificacion=true."""
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT id, nombre, email FROM clientes WHERE verificacion = 0 OR ? ORDER BY id",
            (incluir_verificacion,),
        ).fetchall()
    return [dict(r) for r in rows]


@app.post(
    "/api/v1/clientes",
    response_model=ClienteOut,
    status_code=status.HTTP_201_CREATED,
    tags=["clientes"],
)
def crear_cliente(cliente: ClienteIn, verificacion: bool = Depends(es_verificacion)) -> dict:
    try:
        with db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO clientes (nombre, email, verificacion) VALUES (?, ?, ?)",
                (cliente.nombre, cliente.email, verificacion),
            )
            nuevo_id = cur.lastrowid
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="el email ya está registrado") from exc
    return {"id": nuevo_id, **cliente.model_dump()}


@app.get("/api/v1/clientes/{cliente_id}", response_model=ClienteOut, tags=["clientes"])
def obtener_cliente(cliente_id: int) -> dict:
    with db.connect() as conn:
        row = conn.execute("SELECT id, nombre, email FROM clientes WHERE id = ?", (cliente_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="cliente no encontrado")
    return dict(row)
