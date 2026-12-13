#!/usr/bin/env python3
"""Verificación de una versión publicada.

Uso:
  python3 tests/smoke/produccion.py https://dominio            # ruta activa, incluye una escritura
  python3 tests/smoke/produccion.py https://dominio --candidato # color inactivo, solo lectura
"""

import json
import re
import sys
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

TIEMPO = 10
# Código de salida para fallos transitorios (EX_TEMPFAIL): el despliegue reintenta solo estos.
TRANSITORIO = 75
ESTADOS_TRANSITORIOS = {404, 429, 502, 503, 504}
# Cabeceras de seguridad de la web (fragmento esperado en cada valor). Su ausencia es definitiva.
CABECERAS = {
    "Content-Security-Policy": "default-src 'self'",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Embedder-Policy": "require-corp",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=()",
    "X-Content-Type-Options": "nosniff",
}


def fallar(mensaje, transitorio=False):
    print(f"VERIFICACION FALLIDA{' (transitoria)' if transitorio else ''}: {mensaje}", file=sys.stderr)
    raise SystemExit(TRANSITORIO if transitorio else 1)


def comprobar_cabeceras(base, ruta):
    try:
        with urlopen(Request(base + ruta), timeout=TIEMPO) as resp:  # noqa: S310 - esquema validado
            faltan = [n for n, v in CABECERAS.items() if v not in (resp.headers.get(n) or "")]
    except HTTPError as exc:
        fallar(f"GET {ruta}: {exc.code}", transitorio=exc.code in ESTADOS_TRANSITORIOS)
    except (URLError, OSError) as exc:
        fallar(f"GET {ruta}: {exc}", transitorio=True)
    if faltan:
        fallar(f"GET {ruta}: faltan cabeceras de seguridad: {', '.join(faltan)}")
    print(f"GET {ruta} -> cabeceras de seguridad presentes")


def pedir(base, metodo, ruta, estado, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = Request(base + ruta, data=datos, method=metodo)
    if datos is not None:
        req.add_header("Content-Type", "application/json")
        # Marca los registros sintéticos: las API los excluyen de los listados de la demostración.
        req.add_header("X-Verificacion", "1")
    try:
        with urlopen(req, timeout=TIEMPO) as resp:  # noqa: S310 - el esquema se valida en main()
            codigo, raw = resp.status, resp.read()
    except HTTPError as exc:
        codigo, raw = exc.code, exc.read()
    except (URLError, OSError) as exc:
        fallar(f"{metodo} {ruta}: {exc}", transitorio=True)
    if codigo != estado:
        fallar(f"{metodo} {ruta}: se esperaba {estado} y llegó {codigo}", transitorio=codigo in ESTADOS_TRANSITORIOS)
    print(f"{metodo} {ruta} -> {codigo}")
    if ruta.startswith(("/api/", "/_candidato/api/")):
        try:
            return json.loads(raw.decode())
        except (UnicodeDecodeError, json.JSONDecodeError):
            fallar(f"{metodo} {ruta}: la respuesta no es JSON")
    return raw


def main():
    args = sys.argv[1:]
    candidato = "--candidato" in args
    urls = [a for a in args if a != "--candidato"]
    if len(urls) != 1 or not re.fullmatch(r"https?://[A-Za-z0-9.-]+(:[0-9]+)?", urls[0]):
        fallar("uso: produccion.py https://dominio [--candidato]")
    base, prefijo = urls[0], "/_candidato" if candidato else ""

    if b"Clientes y pedidos" not in pedir(base, "GET", f"{prefijo}/", 200):
        fallar("la página principal no contiene 'Clientes y pedidos'")
    comprobar_cabeceras(base, f"{prefijo}/")
    for coleccion in ("clientes", "pedidos"):
        if not isinstance(pedir(base, "GET", f"{prefijo}/api/v1/{coleccion}", 200), list):
            fallar(f"/api/v1/{coleccion} no devolvió una lista")
    if candidato:
        print("VERIFICACION CANDIDATO OK")
        return

    sufijo = uuid.uuid4().hex[:10]
    cliente_in = {"nombre": f"Verificación {sufijo}", "email": f"verificacion-{sufijo}@example.com"}
    cliente = pedir(base, "POST", "/api/v1/clientes", 201, cliente_in)
    pedido_in = {"cliente_id": cliente.get("id"), "descripcion": f"pedido de verificación {sufijo}", "valor": 1.0}
    pedido = pedir(base, "POST", "/api/v1/pedidos", 201, pedido_in)
    if pedir(base, "GET", f"/api/v1/pedidos/{pedido.get('id')}", 200) != pedido:
        fallar("el pedido consultado no coincide con el registrado")
    for coleccion, registro in (("clientes", cliente), ("pedidos", pedido)):
        if any(r.get("id") == registro.get("id") for r in pedir(base, "GET", f"/api/v1/{coleccion}", 200)):
            fallar(f"el registro de verificación aparece en el listado de {coleccion}")
    print("PRODUCCION OK")


if __name__ == "__main__":
    main()
