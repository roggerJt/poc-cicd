#!/usr/bin/env python3
"""Integración efímera. Uso: python3 tests/smoke/integracion.py http://127.0.0.1:18100"""

import json
import sys
import uuid
from http.client import HTTPConnection

URL, HOST, PUERTO, TIEMPO = "http://127.0.0.1:18100", "127.0.0.1", 18100, 10
CABECERAS_SEGURIDAD = {
    "Content-Security-Policy": "default-src 'self'",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Embedder-Policy": "require-corp",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=()",
    "X-Content-Type-Options": "nosniff",
}


def fallar(mensaje):
    print(f"INTEGRACION FALLIDA: {mensaje}", file=sys.stderr)
    raise SystemExit(1)


def solicitar(metodo, ruta, datos=None, headers=None):
    conn = HTTPConnection(HOST, PUERTO, timeout=TIEMPO)
    try:
        conn.request(metodo, ruta, body=datos, headers=headers or {})
        resp = conn.getresponse()
        resp.read()
        return resp.status, resp.headers
    except OSError as exc:
        fallar(f"{metodo} {ruta}: {exc}")
    finally:
        conn.close()


def comprobar_seguridad():
    """Cabeceras de la web y rechazo de escrituras que no son JSON (hallazgos de ZAP)."""
    for ruta in ("/", "/app.js", "/api/v1/clientes"):
        _, cabeceras = solicitar("GET", ruta)
        for nombre, valor in CABECERAS_SEGURIDAD.items():
            if valor not in (cabeceras.get(nombre) or ""):
                fallar(f"GET {ruta}: falta la cabecera {nombre}: {valor}")
    formulario = {"Content-Type": "application/x-www-form-urlencoded"}
    for ruta in ("/api/v1/clientes", "/api/v1/pedidos"):
        codigo, _ = solicitar("POST", ruta, b"nombre=x&email=x%40example.com", formulario)
        if codigo != 415:
            fallar(f"POST {ruta} con formulario: se esperaba 415 y llegó {codigo}")


def pedir(metodo, ruta, estado, cuerpo=None, igual=None):
    """No sigue redirecciones. Si igual no es None, el cuerpo debe ser == igual."""
    conn = HTTPConnection(HOST, PUERTO, timeout=TIEMPO)
    try:
        datos, headers = None, {}
        if cuerpo is not None:
            datos = json.dumps(cuerpo).encode()
            headers["Content-Type"] = "application/json"
        conn.request(metodo, ruta, body=datos, headers=headers)
        resp = conn.getresponse()
        raw, codigo = resp.read(), resp.status
        correlacion = resp.getheader("X-Correlation-ID")
    except OSError as exc:
        fallar(f"{metodo} {ruta}: {exc}")
    finally:
        conn.close()
    if 300 <= codigo < 400:
        fallar(f"{metodo} {ruta}: redirección no permitida")
    if codigo != estado:
        fallar(f"{metodo} {ruta}: se esperaba {estado} y llegó {codigo}")
    if ruta.startswith("/api/") and not (correlacion or "").strip():
        fallar(f"{metodo} {ruta}: X-Correlation-ID ausente o vacío")
    dato = raw
    if ruta.startswith("/api/"):
        try:
            dato = json.loads(raw.decode())
        except (UnicodeDecodeError, json.JSONDecodeError):
            fallar(f"{metodo} {ruta}: la respuesta no es JSON")
    if igual is not None and dato != igual:
        fallar(f"{metodo} {ruta}: el contenido no coincide")
    return dato


def main():
    if sys.argv[1:] != [URL]:
        fallar(f"único argumento permitido: {URL}")
    sufijo = uuid.uuid4().hex
    cliente_in = {"nombre": f"Integracion {sufijo[:12]}", "email": f"integracion-{sufijo}@example.com"}
    pedido_in = {"descripcion": f"pedido {sufijo[:16]}", "valor": 100.5}
    if b"Clientes y pedidos" not in pedir("GET", "/", 200):
        fallar("GET /: falta el texto 'Clientes y pedidos'")
    pedir("GET", "/app.js", 200)
    pedir("GET", "/app.css", 200)
    comprobar_seguridad()
    alta = pedir("POST", "/api/v1/clientes", 201, cliente_in)
    cliente = {"id": alta.get("id") if isinstance(alta, dict) else None, **cliente_in}
    if alta != cliente or type(cliente["id"]) is not int or cliente["id"] <= 0:
        fallar("POST /api/v1/clientes: el contenido no coincide")
    clientes = pedir("GET", "/api/v1/clientes", 200)
    if not isinstance(clientes, list) or clientes.count(cliente) != 1:
        fallar("GET /api/v1/clientes: se esperaba una aparición del cliente creado")
    pedir("GET", f"/api/v1/clientes/{cliente['id']}", 200, igual=cliente)
    pedir("POST", "/api/v1/clientes", 409, cliente_in, igual={"detail": "el email ya está registrado"})
    cuerpo = {"cliente_id": cliente["id"], **pedido_in}
    alta_pedido = pedir("POST", "/api/v1/pedidos", 201, cuerpo)
    pedido = {"id": alta_pedido.get("id") if isinstance(alta_pedido, dict) else None, **cuerpo}
    if alta_pedido != pedido or type(pedido["id"]) is not int or pedido["id"] <= 0:
        fallar("POST /api/v1/pedidos: el contenido no coincide")
    pedidos = pedir("GET", "/api/v1/pedidos", 200)
    if not isinstance(pedidos, list) or pedidos.count(pedido) != 1:
        fallar("GET /api/v1/pedidos: se esperaba una aparición del pedido creado")
    pedir("GET", f"/api/v1/pedidos/{pedido['id']}", 200, igual=pedido)
    pedir("POST", "/api/v1/pedidos", 422, {
        "cliente_id": 2147483647,
        "descripcion": f"ausente {pedido_in['descripcion']}",
        "valor": pedido_in["valor"],
    }, igual={"detail": "el cliente no existe"})
    pedir("POST", "/api/v1/pedidos", 422, {
        "cliente_id": cliente["id"],
        "descripcion": f"cero {pedido_in['descripcion']}",
        "valor": 0,
    })
    comprobar_verificacion(sufijo)
    print("INTEGRACION OK")


def comprobar_verificacion(sufijo):
    """Los registros con X-Verificacion: 1 atraviesan la web pero no aparecen en los listados."""
    cuerpo = json.dumps({"nombre": f"Verificación {sufijo[:10]}", "email": f"verificacion-{sufijo}@example.com"})
    marca = {"Content-Type": "application/json", "X-Verificacion": "1"}
    codigo, _ = solicitar("POST", "/api/v1/clientes", cuerpo.encode(), marca)
    if codigo != 201:
        fallar(f"POST /api/v1/clientes con X-Verificacion: se esperaba 201 y llegó {codigo}")
    nombres = {c["nombre"] for c in pedir("GET", "/api/v1/clientes", 200)}
    if f"Verificación {sufijo[:10]}" in nombres:
        fallar("GET /api/v1/clientes: el registro de verificación aparece en el listado")
    todos = pedir("GET", "/api/v1/clientes?incluir_verificacion=true", 200)
    if f"Verificación {sufijo[:10]}" not in {c["nombre"] for c in todos}:
        fallar("GET /api/v1/clientes?incluir_verificacion=true: falta el registro de verificación")


if __name__ == "__main__":
    main()
