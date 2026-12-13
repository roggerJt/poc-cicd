#!/usr/bin/env bash
# Publica la versión completa sin dar acceso externo a los puertos del laboratorio.
set -euo pipefail
cd "$(dirname "$0")"
export COMPOSE_DISABLE_ENV_FILE=1 REGISTRY="${1:?registro}" VERSION="${2:?SHA}"
[[ $REGISTRY =~ ^[a-z0-9._/-]+$ && $VERSION =~ ^[a-f0-9]{40}$ ]] || exit 2

dc() { docker compose -f release.yml "$@"; }
entrada() { dc exec -T entrada "$@"; }
dc up -d --no-recreate --wait entrada
anterior=$(entrada sh -ec 'sed -n "1s/^# activo //p" /etc/nginx/conf.d/default.conf')
case "$anterior" in
  blue) nuevo=green ;;
  green|'') nuevo=blue ;;
  *) echo 'Estado de entrada no reconocido' >&2; exit 1 ;;
esac

detener_candidato() {
  dc stop "web-$nuevo" "pedidos-$nuevo" "clientes-$nuevo"
}
echo "Preparando $VERSION en $nuevo (anterior: ${anterior:-ninguno})"
trap detener_candidato EXIT
dc up -d --wait --wait-timeout 90 "clientes-$nuevo" "pedidos-$nuevo" "web-$nuevo"
for ruta in / /api/v1/clientes /api/v1/pedidos; do
  entrada wget -q -T 5 -O /dev/null "http://web-$nuevo:8080$ruta"
done

# Se conserva la configuración anterior y se recarga sin cortar conexiones en curso.
restaurar() {
  echo 'Fallo de conmutación: restaurando la ruta anterior' >&2
  entrada sh -ec 'cd /etc/nginx/conf.d; cp anterior.bak default.conf; nginx -t; nginx -s reload'
  detener_candidato
}
entrada sh -ec 'cd /etc/nginx/conf.d; cp default.conf anterior.bak'
trap restaurar EXIT
entrada sh -ec 'cd /etc/nginx/conf.d; cat > candidato.tmp; mv candidato.tmp default.conf; nginx -t; nginx -s reload' <<NGINX
# activo $nuevo
server {
    listen 80;
    resolver 127.0.0.11 valid=5s ipv6=off;
    location = /_version { return 200 "$nuevo $VERSION"; }
    location / {
        set \$destino web-$nuevo;
        proxy_pass http://\$destino:8080;
    }
}
NGINX
base=http://127.0.0.1:18180
for intento in {1..15}; do
  if [[ $(curl -fsS --max-time 3 "$base/_version") == "$nuevo $VERSION" ]]; then break; fi
  echo "Esperando la nueva ruta ($intento/15)"
  sleep 1
done
[[ $(curl -fsS --max-time 3 "$base/_version") == "$nuevo $VERSION" ]]
for ruta in / /api/v1/clientes /api/v1/pedidos; do
  curl -fsS --max-time 8 "$base$ruta" >/dev/null
done
trap - EXIT
echo "Versión activa: $nuevo $VERSION"
if [[ -n $anterior ]]; then
  dc stop "web-$anterior" "pedidos-$anterior" "clientes-$anterior"
fi
