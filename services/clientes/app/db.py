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
        _migrar_verificacion(conn)


def _migrar_verificacion(conn: sqlite3.Connection) -> None:
    """Migración compatible: el color anterior sigue insertando sin la columna (vale 0).

    Los registros que dejaron las verificaciones previas a la columna se marcan por su patrón.
    """
    columnas = {fila[1] for fila in conn.execute("PRAGMA table_info(clientes)")}
    if "verificacion" in columnas:
        return
    try:
        conn.execute("ALTER TABLE clientes ADD COLUMN verificacion INTEGER NOT NULL DEFAULT 0")
    except sqlite3.OperationalError as exc:  # el otro color la agregó al mismo tiempo
        if "duplicate column" not in str(exc):
            raise
        return
    conn.execute(
        "UPDATE clientes SET verificacion = 1 WHERE nombre LIKE ? AND email LIKE ?",
        ("Verificación %", "verificacion-%@example.com"),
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
