#!/bin/sh
# Genera la ruta según el color activo. El color contrario queda accesible en /_candidato/ solo por GET.
set -eu
case "${ACTIVO:-}" in
  blue) CANDIDATO=green ;;
  green) CANDIDATO=blue ;;
  *) echo "ACTIVO debe ser blue o green" >&2; exit 1 ;;
esac
sed -e "s/@ACTIVO@/$ACTIVO/g" -e "s/@CANDIDATO@/$CANDIDATO/g" /etc/nginx/ruta.conf.tpl > /tmp/ruta.conf
exec nginx -g 'daemon off;'
