#!/usr/bin/env bash
# Medición de la LÍNEA BASE (modelo tradicional): cronometra un despliegue manual real
# del mismo microservicio, paso a paso, y lo registra en data/mediciones_manual.csv.
# El operador ejecuta cada paso a mano y confirma su resultado. No se simula nada.
# Uso: scripts/despliegue_manual_cronometrado.sh <servicio> <sha_commit>
set -euo pipefail
SERVICE="${1:?servicio}"; SHA="${2:?sha del commit a desplegar}"
CSV="data/mediciones_manual.csv"
mkdir -p data
[[ -f "$CSV" ]] || echo "id,modelo,fecha,sha,commit_ts,inicio,fin,tiempo_ciclo_s,duracion_job_despliegue_s,lead_time_s,resultado,observaciones" > "$CSV"
COMMIT_TS="$(git show -s --format=%cI "$SHA")"
PASOS=(
  "Ejecutar pruebas localmente: (cd services/$SERVICE && pytest -q)"
  "Construir la imagen: docker build -t $SERVICE:$SHA services/$SERVICE"
  "Exportar la imagen: docker save $SERVICE:$SHA | gzip > /tmp/$SERVICE.tar.gz"
  "Copiar al servidor: scp /tmp/$SERVICE.tar.gz usuario@servidor:/tmp/"
  "En el servidor: docker load < /tmp/$SERVICE.tar.gz"
  "En el servidor: editar la versión de la imagen y reiniciar el contenedor del servicio"
  "Verificar manualmente con curl los endpoints principales a través del gateway"
)
INICIO="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; T0="$(date +%s)"; FALLIDOS=()
for i in "${!PASOS[@]}"; do
  echo; echo "Paso $((i+1))/${#PASOS[@]}: ${PASOS[$i]}"
  read -r -p "  ¿Resultado? [o=ok / f=falló] " r
  [[ "$r" == "f" ]] && FALLIDOS+=("$((i+1))")
done
FIN="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; T1="$(date +%s)"
read -r -p "¿El servicio quedó operativo sin necesidad de corrección o reversión? [s/n] " ok
RES="exito"; [[ "$ok" == "s" ]] || RES="fallo"
read -r -p "Observaciones (opcional): " OBS
LEAD=""
if [[ "$RES" == "exito" ]]; then
  LEAD=$(( T1 - $(date -d "$COMMIT_TS" +%s) ))
fi
ID="manual-$(date +%s)"
echo "$ID,manual,${INICIO%%T*},$SHA,$COMMIT_TS,$INICIO,$FIN,$((T1-T0)),,${LEAD},$RES,\"pasos_fallidos=${FALLIDOS[*]:-ninguno}; ${OBS//\"/}\"" >> "$CSV"
echo "Registro agregado a $CSV (duración: $((T1-T0)) s, resultado: $RES)"
