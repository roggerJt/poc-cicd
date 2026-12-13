#!/usr/bin/env python3
"""Configura (sin desplegar) el servicio compose de producción en Dokploy.

Idempotente: reutiliza el proyecto, el servicio y los dominios si ya existen.
Variables de entorno: DOKPLOY_HOST, DOKPLOY (clave de API), PROMETHEUS_HASH,
PROMETHEUS_PASSWORD, GRAFANA_PROD_PASSWORD. No imprime secretos.

Uso: python3 deploy/dokploy/configurar.py [--https]
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PROYECTO, ENTORNO = "poc-cicd", "production"
NOMBRE, APP = "produccion-blue-green", "poc-cicd-prod"
REGISTRO = "ghcr.io/roggerjt/poc-cicd"
DOMINIOS = {"entrada": 8080, "grafana": 3000, "prometheus": 9090}
BASE = Path(__file__).resolve().parent


def api(metodo, ruta, datos=None):
    host = os.environ["DOKPLOY_HOST"].rstrip("/")
    url = f"{host}/api/{ruta}"
    if metodo == "GET" and datos:
        url, datos = f"{url}?{urlencode(datos)}", None
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    req = Request(url, data=cuerpo, method=metodo)
    req.add_header("x-api-key", os.environ["DOKPLOY"])
    req.add_header("Content-Type", "application/json")
    try:
        with urlopen(req, timeout=60) as resp:  # noqa: S310 - host propio por HTTPS
            texto = resp.read().decode()
    except HTTPError as exc:
        raise SystemExit(f"{ruta}: HTTP {exc.code} {exc.read().decode()[:300]}") from None
    return json.loads(texto) if texto else None


def main() -> int:
    https = "--https" in sys.argv[1:]
    for var in ("DOKPLOY_HOST", "DOKPLOY", "PROMETHEUS_HASH", "PROMETHEUS_PASSWORD", "GRAFANA_PROD_PASSWORD"):
        if not os.environ.get(var):
            raise SystemExit(f"Falta la variable {var}")

    proyecto = next(p for p in api("GET", "project.all") if p["name"] == PROYECTO)
    entorno = next(e for e in proyecto["environments"] if e["name"] == ENTORNO)
    compose = next((c for c in entorno.get("compose", []) if c["name"] == NOMBRE), None)
    if compose is None:
        compose = api("POST", "compose.create", {
            "name": NOMBRE, "appName": APP, "environmentId": entorno["environmentId"],
            "composeType": "docker-compose", "sourceType": "raw",
            "description": "Prueba de concepto CI/CD: blue-green con reversión automática",
        })
        print("Servicio compose creado")
    compose = api("GET", "compose.one", {"composeId": compose["composeId"]})

    hosts = {d["serviceName"]: d["host"] for d in compose.get("domains", [])}
    for servicio, puerto in DOMINIOS.items():
        if servicio in hosts:
            continue
        host = api("POST", "domain.generateDomain", {"appName": f"poc-{servicio}"})
        api("POST", "domain.create", {
            "host": host, "path": "/", "port": puerto, "https": https,
            "certificateType": "letsencrypt" if https else "none",
            "composeId": compose["composeId"], "serviceName": servicio, "domainType": "compose",
        })
        hosts[servicio] = host
        print(f"Dominio creado para {servicio}")

    esquema = "https" if https else "http"
    archivo = subprocess.run(
        [sys.executable, str(BASE / "empaquetar.py")], check=True, capture_output=True, env=os.environ
    ).stdout.decode("utf-8")
    entorno_app = "\n".join([
        f"REGISTRY={REGISTRO}",
        f"GRAFANA_ADMIN_PASSWORD={os.environ['GRAFANA_PROD_PASSWORD']}",
        f"GRAFANA_URL={esquema}://{hosts['grafana']}",
        f"PROMETHEUS_PASSWORD={os.environ['PROMETHEUS_PASSWORD']}",
    ])
    api("POST", "compose.update", {
        "composeId": compose["composeId"], "sourceType": "raw", "composeFile": archivo,
        "env": entorno_app, "isolatedDeployment": True, "pullImages": True, "autoDeploy": True,
    })
    compose = api("GET", "compose.one", {"composeId": compose["composeId"]})
    resultado = {
        "composeId": compose["composeId"], "appName": compose["appName"],
        "urls": {s: f"{esquema}://{h}" for s, h in hosts.items()},
        "isolatedDeployment": compose.get("isolatedDeployment"), "pullImages": compose.get("pullImages"),
        "refreshToken": bool(compose.get("refreshToken")),
    }
    print(json.dumps(resultado, indent=2))
    # El webhook se guarda solo en el archivo local indicado (fuera de Git) para registrarlo como secreto.
    destino = os.environ.get("WEBHOOK_SALIDA")
    if destino and compose.get("refreshToken"):
        host = os.environ["DOKPLOY_HOST"].rstrip("/")
        Path(destino).write_text(f"{host}/api/deploy/compose/{compose['refreshToken']}", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
