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


@contextmanager
def connect():
    conn = sqlite3.connect(db_path(), timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
