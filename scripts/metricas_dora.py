#!/usr/bin/env python3
"""Extrae mediciones reales del pipeline desde la API de GitHub Actions.

Genera data/mediciones_pipeline.csv con una fila por ejecución del workflow
ci-cd en la rama main. No inventa valores: si una ejecución no llegó al job de
despliegue, se registra como tal.

Uso:
    export GITHUB_TOKEN=<token con permiso de lectura de Actions>
    python scripts/metricas_dora.py --repo usuario/poc-cicd --desde 2026-01-01
"""

import argparse
import csv
import json
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

API = "https://api.github.com"
CAMPOS = [
    "id", "modelo", "fecha", "sha", "commit_ts", "inicio", "fin",
    "tiempo_ciclo_s", "duracion_job_despliegue_s", "lead_time_s", "resultado", "observaciones",
]


def gh(path: str, token: str) -> dict:
    req = urllib.request.Request(
        f"{API}{path}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:  # nosec B310 - URL fija de la API de GitHub
        return json.load(r)


def ts(valor: str | None) -> datetime | None:
    return datetime.fromisoformat(valor.replace("Z", "+00:00")) if valor else None


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo", required=True, help="propietario/repositorio")
    p.add_argument("--desde", required=True, help="fecha AAAA-MM-DD")
    p.add_argument("--workflow", default="ci-cd.yml")
    p.add_argument("--salida", default="data/mediciones_pipeline.csv")
    a = p.parse_args()
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        print("Defina GITHUB_TOKEN", file=sys.stderr)
        return 1

    filas, pagina = [], 1
    while True:
        datos = gh(
            f"/repos/{a.repo}/actions/workflows/{a.workflow}/runs"
            f"?branch=main&event=push&per_page=100&page={pagina}&created=>={a.desde}",
            token,
        )
        runs = datos.get("workflow_runs", [])
        if not runs:
            break
        for run in runs:
            if run["status"] != "completed":
                continue
            jobs = gh(f"/repos/{a.repo}/actions/runs/{run['id']}/jobs?per_page=100", token)["jobs"]
            dep = next((j for j in jobs if j["name"].startswith("Despliegue")), None)
            commit_ts = ts((run.get("head_commit") or {}).get("timestamp"))
            inicio = ts(run.get("run_started_at"))
            obs = ""
            if dep is None or dep.get("conclusion") in (None, "skipped"):
                fin, dur_dep, resultado = ts(run["updated_at"]), "", "no_desplegado"
                obs = f"pipeline {run['conclusion']} antes del despliegue"
            else:
                fin = ts(dep["completed_at"])
                dur_dep = int((fin - ts(dep["started_at"])).total_seconds())
                resultado = "exito" if dep["conclusion"] == "success" else "fallo"
            filas.append({
                "id": run["id"], "modelo": "pipeline", "fecha": inicio.date().isoformat(),
                "sha": run["head_sha"][:7], "commit_ts": commit_ts.isoformat() if commit_ts else "",
                "inicio": inicio.isoformat(), "fin": fin.isoformat(),
                "tiempo_ciclo_s": int((fin - inicio).total_seconds()),
                "duracion_job_despliegue_s": dur_dep,
                "lead_time_s": int((fin - commit_ts).total_seconds()) if commit_ts and resultado == "exito" else "",
                "resultado": resultado, "observaciones": obs,
            })
        pagina += 1

    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    with open(a.salida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(sorted(filas, key=lambda r: r["inicio"]))
    print(f"{len(filas)} ejecuciones registradas en {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
