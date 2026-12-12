#!/usr/bin/env bash
# Rollback manual: devuelve el tráfico al color anterior de un servicio.
# Uso: ./deploy/rollback.sh <clientes|pedidos>
set -euo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
SERVICE="${1:?servicio requerido}"
ACTIVE="$(active_color "$SERVICE")"
[[ "$ACTIVE" == "none" ]] && { echo "No hay despliegue activo" >&2; exit 1; }
if [[ "$ACTIVE" == "blue" ]]; then PREV="green"; else PREV="blue"; fi
[[ -f "$STATE_DIR/$SERVICE.$PREV.image" ]] || { echo "No existe versión previa en $PREV" >&2; exit 1; }
START_S="$(date +%s)"
dc up -d --no-deps "$SERVICE-$PREV"
sleep 15
CLI="$(active_color clientes)"; PED="$(active_color pedidos)"
if [[ "$SERVICE" == "clientes" ]]; then CLI="$PREV"; else PED="$PREV"; fi
render_kong "$CLI" "$PED" > gateway/kong.yml
apply_kong_config gateway/kong.yml
echo "$PREV" > "$STATE_DIR/$SERVICE.active"
dc stop "$SERVICE-$ACTIVE"
log "Rollback de $SERVICE a $PREV completado en $(( $(date +%s) - START_S )) s"
