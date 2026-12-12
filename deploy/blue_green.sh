#!/usr/bin/env bash
# Despliegue blue-green de un microservicio detrás de Kong.
# Uso: ./deploy/blue_green.sh <clientes|pedidos> <tag_imagen>
# Registra cada ejecución en deploy/state/despliegues.csv (insumo de las métricas).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"

SERVICE="${1:?servicio requerido (clientes|pedidos)}"
TAG="${2:?tag de imagen requerido}"
[[ "$SERVICE" == "clientes" || "$SERVICE" == "pedidos" ]] || { echo "servicio inválido" >&2; exit 2; }

ACTIVE="$(active_color "$SERVICE")"
if [[ "$ACTIVE" == "blue" ]]; then IDLE="green"; else IDLE="blue"; fi
IMAGE="${REGISTRY}/${SERVICE}:${TAG}"
START_TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; START_S="$(date +%s)"
CSV="$STATE_DIR/despliegues.csv"
[[ -f "$CSV" ]] || echo "inicio_utc,servicio,tag,color_destino,resultado,duracion_s" > "$CSV"

record() { echo "${START_TS},${SERVICE},${TAG},${IDLE},$1,$(( $(date +%s) - START_S ))" >> "$CSV"; }

log "Servicio=$SERVICE activo=$ACTIVE destino=$IDLE imagen=$IMAGE"
echo "$IMAGE" > "$STATE_DIR/$SERVICE.$IDLE.image"

dc pull "$SERVICE-$IDLE"
dc up -d --no-deps "$SERVICE-$IDLE"

log "Esperando estado healthy de $SERVICE-$IDLE"
STATUS="starting"
for _ in $(seq 1 30); do
  CID="$(dc ps -q "$SERVICE-$IDLE")"
  STATUS="$(docker inspect -f '{{.State.Health.Status}}' "$CID" 2>/dev/null || echo unknown)"
  [[ "$STATUS" == "healthy" ]] && break
  sleep 2
done
if [[ "$STATUS" != "healthy" ]]; then
  log "ERROR: $SERVICE-$IDLE no alcanzó estado healthy ($STATUS). Se aborta sin afectar el tráfico."
  dc stop "$SERVICE-$IDLE"; record "fallo_healthcheck"; exit 1
fi

# Colores resultantes tras la conmutación
CLI_COLOR="$(active_color clientes)"; PED_COLOR="$(active_color pedidos)"
[[ "$CLI_COLOR" == "none" ]] && CLI_COLOR="blue"
[[ "$PED_COLOR" == "none" ]] && PED_COLOR="blue"
if [[ "$SERVICE" == "clientes" ]]; then CLI_COLOR="$IDLE"; else PED_COLOR="$IDLE"; fi

render_kong "$CLI_COLOR" "$PED_COLOR" > gateway/kong.yml.new
chmod 600 gateway/kong.yml.new
log "Conmutando tráfico en Kong hacia $SERVICE-$IDLE"
apply_kong_config gateway/kong.yml.new

if "$ROOT/tests/smoke/smoke_test.sh" "http://127.0.0.1:8000" "$DEMO_API_KEY"; then
  mv gateway/kong.yml.new gateway/kong.yml
  echo "$IDLE" > "$STATE_DIR/$SERVICE.active"
  if [[ "$ACTIVE" != "none" ]]; then
    log "Deteniendo color anterior $SERVICE-$ACTIVE (su imagen se conserva para rollback)"
    dc stop "$SERVICE-$ACTIVE"
  fi
  record "exito"
  log "Despliegue completado en $(( $(date +%s) - START_S )) s"
else
  log "Smoke test fallido: ROLLBACK a la configuración anterior"
  apply_kong_config gateway/kong.yml
  dc stop "$SERVICE-$IDLE"
  rm -f gateway/kong.yml.new
  record "rollback"
  exit 1
fi
