#!/bin/sh
# Publica en /_version el color y el commit de la instancia, sin exponer otras variables.
set -eu
case "${APP_COLOR:-local}" in
  blue|green|local) ;;
  *) echo "APP_COLOR no válido" >&2; exit 1 ;;
esac
printf '%s %s' "${APP_COLOR:-local}" "${APP_VERSION:-dev}" > /tmp/_version
exec nginx -g 'daemon off;'
