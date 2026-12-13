#!/usr/bin/env python3
"""Genera el compose en un solo archivo para el servicio "raw" de Dokploy.

Sustituye cada config `{file: ./x}` por su contenido en línea (con `$` escapado como `$$`,
para que Compose no lo interpole) y coloca el hash bcrypt de Prometheus.

Uso: PROMETHEUS_HASH='$2y$...' python3 deploy/dokploy/empaquetar.py > compose.dokploy.yml
"""

import os
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONFIG = re.compile(r"^  (?P<nombre>[a-z_]+): \{file: \./(?P<archivo>[A-Za-z0-9._-]+)\}$")


def main() -> int:
    hash_prom = os.environ.get("PROMETHEUS_HASH", "")
    if not re.fullmatch(r"\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}", hash_prom):
        print("PROMETHEUS_HASH debe ser un hash bcrypt", file=sys.stderr)
        return 2
    salida, en_configs = [], False
    for linea in (BASE / "compose.yml").read_text(encoding="utf-8").splitlines():
        if linea == "configs:":
            en_configs = True
        elif linea and not linea.startswith(" "):
            en_configs = False
        coincide = CONFIG.match(linea) if en_configs else None
        if not coincide:
            salida.append(linea)
            continue
        texto = (BASE / coincide["archivo"]).read_text(encoding="utf-8")
        texto = texto.replace("@PROMETHEUS_HASH@", hash_prom).replace("$", "$$")
        salida.append(f"  {coincide['nombre']}:")
        salida.append("    content: |")
        salida.extend(f"      {fila}" if fila else "" for fila in texto.splitlines())
    sys.stdout.buffer.write(("\n".join(salida) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
