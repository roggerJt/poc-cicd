#!/usr/bin/env bash
# Primer arranque del entorno en el servidor: gateway + observabilidad.
# Uso: ./deploy/bootstrap.sh
set -euo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
if [[ ! -f gateway/kong.yml ]]; then
  log "Generando configuración inicial de Kong (blue/blue)"
  render_kong blue blue > gateway/kong.yml
  chmod 600 gateway/kong.yml
fi
dc up -d kong prometheus grafana
log "Gateway y observabilidad iniciados. Ejecute ahora deploy/blue_green.sh para cada servicio."
