"""Persistencia del microservicio clientes (patrón base de datos por servicio)."""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


def db_path() -> str:
    return os.getenv("CLIENTES_DB_PATH", "/data/clientes.db")


def init_db() -> None:
    Path(db_path()).parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS clientes (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   nombre TEXT NOT NULL,
                   email TEXT NOT NULL UNIQUE,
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
