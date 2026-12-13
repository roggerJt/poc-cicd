#!/usr/bin/env bash
# El operador realiza cada paso. Este instrumento solo cronometra y registra.
# Uso para la línea base: bash scripts/despliegue_manual_cronometrado.sh conjunto <sha_commit>
set -euo pipefail
if [[ $# != 2 || ! $1 =~ ^(conjunto|clientes|pedidos)$ || ! $2 =~ ^[0-9a-f]{7,40}$ ]]; then
  echo 'Uso: bash scripts/despliegue_manual_cronometrado.sh conjunto <sha_commit>' >&2
  exit 2
fi
SERVICE=$1
SHA=$(git rev-parse --verify "$2^{commit}")
COMMIT_TS=$(git show -s --format=%cI "$SHA")
COMMIT_EPOCH=$(git show -s --format=%ct "$SHA")
CSV="data/mediciones_manual.csv"
if [[ $SERVICE == conjunto ]]; then
  PASOS=(
    "Ejecutar las pruebas de Clientes y Pedidos para $SHA y comprobar la cobertura de ambos."
    "Validar la integración aislada de las dos API y la web según el README."
    "Construir y comprobar las imágenes de clientes, pedidos y web con la misma etiqueta $SHA."
    "Transferir las tres imágenes y los archivos de entrega al servidor autorizado."
    "En el servidor, cargar las imágenes y arrancar los tres componentes del color inactivo."
    "Comprobar las tres rutas del candidato y dirigir la entrada al nuevo color."
    "Verificar /_version (color y SHA), /, /api/v1/clientes y /api/v1/pedidos; detener el color anterior."
  )
else
  # No mezclar las entregas históricas de un solo servicio con las del conjunto.
  CSV="data/mediciones_manual_$SERVICE.csv"
  PASOS=(
  "Ejecutar pruebas localmente: (cd services/$SERVICE && pytest -q)"
  "Construir la imagen: docker build -t $SERVICE:$SHA services/$SERVICE"
  "Exportar la imagen: docker save $SERVICE:$SHA | gzip > /tmp/$SERVICE.tar.gz"
  "Copiar al servidor: scp /tmp/$SERVICE.tar.gz usuario@servidor:/tmp/"
  "En el servidor: docker load < /tmp/$SERVICE.tar.gz"
  "En el servidor: editar la versión de la imagen y reiniciar el contenedor del servicio"
  "Verificar manualmente con curl los endpoints principales a través del gateway"
  )
fi
INICIO=$(date -u +%Y-%m-%dT%H:%M:%SZ); T0=$(date +%s)
RES=exito; FALLO=ninguno
for i in "${!PASOS[@]}"; do
  echo; echo "Paso $((i+1))/${#PASOS[@]}: ${PASOS[$i]}"
  read -r -p "  ¿Resultado? [o=ok / f=falló] " r
  case $r in
    o) ;;
    f) FALLO=$((i+1)); RES=fallo
       if (( FALLO < 5 )); then RES=no_desplegado; fi
       break ;;
    *) echo 'Respuesta inválida. No se registró la medición.' >&2; exit 2 ;;
  esac
done
FIN=$(date -u +%Y-%m-%dT%H:%M:%SZ); T1=$(date +%s)
LEAD=""
if [[ $RES == exito ]]; then
  read -r -p '¿La entrega quedó operativa sin corrección ni reversión? [s/n] ' ok
  case $ok in
    s) LEAD=$((T1-COMMIT_EPOCH)) ;;
    n) RES=fallo ;;
    *) echo 'Respuesta inválida. No se registró la medición.' >&2; exit 2 ;;
  esac
fi
read -r -p 'Observaciones (opcional, sin credenciales): ' OBS
mkdir -p data
[[ -f "$CSV" ]] || echo "id,modelo,fecha,sha,commit_ts,inicio,fin,tiempo_ciclo_s,duracion_job_despliegue_s,lead_time_s,resultado,observaciones" > "$CSV"
printf 'manual-%s,manual,%s,%s,%s,%s,%s,%s,,%s,%s,"alcance=%s; paso_fallido=%s; %s"\n' \
  "$T0" "${INICIO%%T*}" "$SHA" "$COMMIT_TS" "$INICIO" "$FIN" "$((T1-T0))" "$LEAD" "$RES" \
  "$SERVICE" "$FALLO" "${OBS//\"/\"\"}" >> "$CSV"
echo "Registro agregado a $CSV (duración: $((T1-T0)) s, resultado: $RES)"
