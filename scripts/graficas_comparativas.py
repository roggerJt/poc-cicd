#!/usr/bin/env python3
"""Genera la tabla de indicadores y las gráficas comparativas modelo tradicional vs. pipeline.

Lee únicamente datos medidos:
  data/mediciones_manual.csv    (scripts/despliegue_manual_cronometrado.sh)
  data/mediciones_pipeline.csv  (scripts/metricas_dora.py)
  data/incidentes.csv           (registro manual de incidentes, para MTTR)
  services/*/coverage.xml       (artefacto del pipeline)

Si no hay datos suficientes, termina con error en lugar de producir gráficas vacías.
Uso: python scripts/graficas_comparativas.py [--min-muestras 10]
"""

import argparse
import csv
import statistics as st
import sys
import xml.etree.ElementTree as ET  # nosec B405 - archivos locales generados por coverage.py
from datetime import date, datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path("data/figuras")
MODELOS = {"manual": "Modelo tradicional (manual)", "pipeline": "Modelo propuesto (CI/CD)"}


def leer(ruta: str) -> list[dict]:
    p = Path(ruta)
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(filas, campo):
    return [float(r[campo]) for r in filas if r.get(campo) not in ("", None)]


def p90(xs):
    xs = sorted(xs)
    return xs[max(0, round(0.9 * len(xs)) - 1)] if xs else float("nan")


def cobertura() -> str:
    valores = []
    for f in Path("services").glob("*/coverage.xml"):
        valores.append(float(ET.parse(f).getroot().get("line-rate")) * 100)  # nosec B314
    return f"{st.mean(valores):.1f}" if valores else "sin dato"


def resumen(filas: list[dict], incidentes: list[dict]) -> dict:
    desplegadas = [r for r in filas if r["resultado"] in ("exito", "fallo")]
    fechas = [date.fromisoformat(r["fecha"]) for r in desplegadas]
    dias = max(1, (max(fechas) - min(fechas)).days + 1) if fechas else 1
    durs_inc = [
        (datetime.fromisoformat(i["restablecimiento"]) - datetime.fromisoformat(i["inicio"])).total_seconds() / 60
        for i in incidentes
    ]
    ciclo = num(desplegadas, "tiempo_ciclo_s")
    lead = num(desplegadas, "lead_time_s")
    fallos = sum(1 for r in desplegadas if r["resultado"] == "fallo")
    return {
        "n": len(desplegadas),
        "ciclo_mediana_min": st.median(ciclo) / 60 if ciclo else float("nan"),
        "ciclo_p90_min": p90(ciclo) / 60 if ciclo else float("nan"),
        "lead_mediana_h": st.median(lead) / 3600 if lead else float("nan"),
        "frecuencia_dia": (len(desplegadas) - fallos) / dias,
        "tasa_fallo_pct": 100 * fallos / len(desplegadas) if desplegadas else float("nan"),
        "mttr_min": st.mean(durs_inc) if durs_inc else float("nan"),
        "incidentes": len(durs_inc),
        "ciclo": ciclo,
    }


def barras(nombre, titulo, eje, valores):
    fig, ax = plt.subplots(figsize=(6.5, 4))
    etiquetas = [MODELOS[m] for m in valores]
    barras_ = ax.bar(etiquetas, list(valores.values()), color=["#9e9e9e", "#1f4e79"])
    ax.bar_label(barras_, fmt="%.2f")
    ax.set_title(titulo)
    ax.set_ylabel(eje)
    fig.tight_layout()
    fig.savefig(OUT / nombre, dpi=200)
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-muestras", type=int, default=10)
    a = ap.parse_args()
    datos = {"manual": leer("data/mediciones_manual.csv"), "pipeline": leer("data/mediciones_pipeline.csv")}
    inc = leer("data/incidentes.csv")
    R = {m: resumen(datos[m], [i for i in inc if i.get("modelo") == m]) for m in MODELOS}
    for m, r in R.items():
        if r["n"] < a.min_muestras:
            print(f"ERROR: {MODELOS[m]} tiene {r['n']} despliegues medidos (< {a.min_muestras}).", file=sys.stderr)
            return 1
    OUT.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.boxplot([[x / 60 for x in R[m]["ciclo"]] for m in MODELOS], tick_labels=list(MODELOS.values()))
    ax.set_title("Tiempo de ciclo de despliegue (inicio del proceso → fin del intento)")
    ax.set_ylabel("Minutos")
    fig.tight_layout()
    fig.savefig(OUT / "fig_tiempo_ciclo.png", dpi=200)
    plt.close(fig)

    barras("fig_lead_time.png", "Lead time de cambios (mediana)", "Horas", {m: R[m]["lead_mediana_h"] for m in MODELOS})
    barras("fig_tasa_fallo.png", "Tasa de fallo de cambios", "%", {m: R[m]["tasa_fallo_pct"] for m in MODELOS})
    barras("fig_frecuencia.png", "Frecuencia de despliegue", "Despliegues exitosos por día",
           {m: R[m]["frecuencia_dia"] for m in MODELOS})
    if all(R[m]["incidentes"] for m in MODELOS):
        barras("fig_mttr.png", "Tiempo medio de recuperación (MTTR)", "Minutos", {m: R[m]["mttr_min"] for m in MODELOS})

    filas = [
        ("Despliegues medidos (n)", "n", "{:.0f}"),
        ("Tiempo de ciclo, mediana (min)", "ciclo_mediana_min", "{:.2f}"),
        ("Tiempo de ciclo, p90 (min)", "ciclo_p90_min", "{:.2f}"),
        ("Lead time, mediana (h)", "lead_mediana_h", "{:.2f}"),
        ("Frecuencia de despliegue (éxitos por día)", "frecuencia_dia", "{:.2f}"),
        ("Tasa de fallo de cambios (%)", "tasa_fallo_pct", "{:.1f}"),
        ("MTTR (min)", "mttr_min", "{:.1f}"),
        ("Incidentes registrados", "incidentes", "{:.0f}"),
    ]
    with open("data/resumen_indicadores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Indicador", MODELOS["manual"], MODELOS["pipeline"]])
        for etq, k, fmt in filas:
            w.writerow([etq, fmt.format(R["manual"][k]), fmt.format(R["pipeline"][k])])
        w.writerow(["Cobertura de líneas (media por servicio, %)", "no aplica", cobertura()])
    print("Generados: data/resumen_indicadores.csv y data/figuras/*.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
