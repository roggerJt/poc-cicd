#!/usr/bin/env python3
"""Completa los registros de demostración a través de las dos API locales."""

import json
import sys
from http.client import HTTPConnection, HTTPException

# Nombre, identificador del correo de prueba y pedidos en pesos colombianos.
NEGOCIOS = (
    ("Panadería El Trigal", "trigal", {"Mogolla de anís x12": 9600, "Almojábana x6": 7200, "Pan de yuca x8": 10400}),
    ("Taller Rueda Sur", "ruedasur", {"Pastillas de freno delanteras": 86000}),
    ("Café Páramo Alto", "paramo", {
        "Libra de café excelso": 28000, "Café molido 250 g": 18500, "Prensa francesa 350 ml": 64000,
    }),
    ("Librería Macondo", "macondo", {"Cuadernos universitarios x5": 32500}),
    ("Ferretería El Roble", "roble", {"Bombillos LED 9 W x10": 42000, "Cinta métrica 5 m": 18900}),
    ("Floristería Siete Cueros", "sietecueros", {"Ramo de astromelias": 45000, "Materas de barro x4": 36000}),
    ("Droguería La Sabana", "sabana", {"Alcohol antiséptico 700 ml x6": 27600, "Vendas elásticas x12": 19800}),
    ("Café Luma", "luma", {"Tinto grande": 4500, "Torta de chocolate": 12000}),
)


def pedir(servicio, datos=None):
    metodo = "GET" if datos is None else "POST"
    conexion = HTTPConnection(servicio, 8000, timeout=10)
    try:
        cuerpo = json.dumps(datos).encode() if datos is not None else None
        conexion.request(metodo, f"/api/v1/{servicio}", cuerpo, {"Content-Type": "application/json"})
        respuesta = conexion.getresponse()
        if respuesta.status == 409 and servicio == "clientes" and metodo == "POST":
            return None
        if respuesta.status != (200 if datos is None else 201):
            raise RuntimeError(f"{metodo} {servicio}: HTTP {respuesta.status}")
        resultado = json.loads(respuesta.read())
    finally:
        conexion.close()
    if datos is None:
        if not isinstance(resultado, list):
            raise RuntimeError(f"{servicio}: listado inválido")
    elif not isinstance(resultado, dict) or any(resultado.get(k) != v for k, v in datos.items()):
        raise RuntimeError(f"{servicio}: alta no confirmada")
    return resultado


def sembrar():
    clientes = {c["email"]: c for c in pedir("clientes")}
    existentes = {(p["cliente_id"], p["descripcion"]) for p in pedir("pedidos")}
    nuevos, pedidos = 0, 0
    for nombre, alias, productos in NEGOCIOS:
        email = f"demo.{alias}@example.com"
        cliente = clientes.get(email)
        if cliente is None:
            cliente = pedir("clientes", {"nombre": nombre, "email": email})
            if cliente is None:  # Otro registro pudo ocupar el correo después del GET.
                cliente = next((c for c in pedir("clientes") if c["email"] == email), None)
                if cliente is None:
                    raise RuntimeError("Conflicto de correo sin cliente confirmado")
            else:
                nuevos += 1
        if cliente["nombre"] != nombre:
            print("Se omitió un negocio demo: correo en uso por otro cliente.", file=sys.stderr)
            continue
        cliente_id = cliente["id"]
        if type(cliente_id) is not int or cliente_id <= 0:
            raise RuntimeError("Identificador de cliente inválido")
        for descripcion, valor in productos.items():
            if (cliente_id, descripcion) not in existentes:
                pedir("pedidos", {"cliente_id": cliente_id, "descripcion": descripcion, "valor": valor})
                pedidos += 1
    return nuevos, pedidos


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("El seed local no acepta argumentos.")
    try:
        clientes, pedidos = sembrar()
    except RuntimeError as exc:
        sys.exit(f"Falló la carga demo: {exc}")
    except (OSError, HTTPException, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"No se pudo consultar o validar la respuesta de las API: {type(exc).__name__}")
    print(f"Clientes creados: {clientes}. Pedidos creados: {pedidos}.")
