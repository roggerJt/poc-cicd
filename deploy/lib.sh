#!/usr/bin/env bash
# Funciones comunes de despliegue. Se carga con: source deploy/lib.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE_DIR="$ROOT/deploy/state"
mkdir -p "$STATE_DIR"

[[ -f "$ROOT/deploy/.env" ]] || { echo "Falta deploy/.env (ver deploy/.env.example)" >&2; exit 1; }
set -a; source "$ROOT/deploy/.env"; set +a

log() { echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*"; }

active_color() {   # $1 = servicio
  cat "$STATE_DIR/$1.active" 2>/dev/null || echo "none"
}

write_images_env() {
  # Construye deploy/state/images.env con la imagen y versión asignadas a cada color.
  local out="$STATE_DIR/images.env"
  : > "$out"
  for svc in clientes pedidos; do
    for color in blue green; do
      local f="$STATE_DIR/$svc.$color.image"
      if [[ -f "$f" ]]; then
        local img; img="$(cat "$f")"
        local up_svc="${svc^^}" up_color="${color^^}"
        echo "${up_svc}_${up_color}_IMAGE=$img" >> "$out"
        echo "${up_svc}_${up_color}_VERSION=${img##*:}" >> "$out"
      fi
    done
  done
}

dc() {
  write_images_env
  docker compose --project-directory "$ROOT" \
    --env-file "$ROOT/deploy/.env" --env-file "$STATE_DIR/images.env" "$@"
}

apply_kong_config() {  # $1 = archivo de configuración declarativa
  curl -fsS -X POST http://127.0.0.1:8001/config -F "config=@$1" > /dev/null
}

render_kong() {        # $1 = color clientes, $2 = color pedidos
  CLIENTES_ACTIVE="$1" PEDIDOS_ACTIVE="$2" "$ROOT/deploy/render_kong.sh"
}
