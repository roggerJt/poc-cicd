"""Persistencia del microservicio pedidos (base de datos propia del servicio)."""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


def db_path() -> str:
    return os.getenv("PEDIDOS_DB_PATH", "/data/pedidos.db")


def init_db() -> None:
    Path(db_path()).parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS pedidos (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   cliente_id INTEGER NOT NULL,
                   descripcion TEXT NOT NULL,
                   valor REAL NOT NULL,
                   creado_en TEXT NOT NULL DEFAULT (datetime('now'))
               )"""
        )
        _migrar_verificacion(conn)


def _migrar_verificacion(conn: sqlite3.Connection) -> None:
    """Migración compatible: el color anterior sigue insertando sin la columna (vale 0).

    Los registros que dejaron las verificaciones previas a la columna se marcan por su patrón.
    """
    columnas = {fila[1] for fila in conn.execute("PRAGMA table_info(pedidos)")}
    if "verificacion" in columnas:
        return
    try:
        conn.execute("ALTER TABLE pedidos ADD COLUMN verificacion INTEGER NOT NULL DEFAULT 0")
    except sqlite3.OperationalError as exc:  # el otro color la agregó al mismo tiempo
        if "duplicate column" not in str(exc):
            raise
        return
    conn.execute(
        "UPDATE pedidos SET verificacion = 1 WHERE descripcion LIKE ?", ("pedido de verificación %",)
    )


@contextmanager
def connect():
    conn = sqlite3.connect(db_path(), timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
