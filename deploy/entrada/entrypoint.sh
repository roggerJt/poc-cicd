#!/bin/sh
# Entrada blue-green. El color activo se lee de /ruta/activo, que escribe el servicio conmutador.
# Cuando cambia, la ruta se regenera y nginx se recarga sin cerrar conexiones: la conmutación no
# recrea este contenedor. Sin archivo se usa ACTIVO de la imagen. El color contrario queda
# accesible en /_candidato/ solo por GET.
#   entrada              sirve y vigila /ruta/activo
#   entrada seleccionar  escribe ACTIVO en /ruta/activo y termina (servicio conmutador)
set -eu
ARCHIVO=/ruta/activo

valido() { [ "$1" = blue ] || [ "$1" = green ]; }

if [ "${1:-}" = seleccionar ]; then
  valido "${ACTIVO:-}" || { echo "ACTIVO debe ser blue o green" >&2; exit 1; }
  printf '%s\n' "$ACTIVO" > "$ARCHIVO.tmp"
  mv -f "$ARCHIVO.tmp" "$ARCHIVO"
  echo "Color activo: $ACTIVO"
  exit 0
fi

leer() { cat "$ARCHIVO" 2> /dev/null || true; }
generar() {
  if [ "$1" = blue ]; then candidato=green; else candidato=blue; fi
  sed -e "s/@ACTIVO@/$1/g" -e "s/@CANDIDATO@/$candidato/g" /etc/nginx/ruta.conf.tpl > /tmp/ruta.conf
}

actual=$(leer)
valido "$actual" || actual=${ACTIVO:-}
valido "$actual" || { echo "ACTIVO debe ser blue o green" >&2; exit 1; }
generar "$actual"

vigilar() {
  while sleep 1; do
    nuevo=$(leer)
    if ! valido "$nuevo" || [ "$nuevo" = "$actual" ]; then continue; fi
    cp /tmp/ruta.conf /tmp/ruta.conf.anterior
    generar "$nuevo"
    if nginx -t -q 2> /dev/null && nginx -s reload 2> /dev/null; then
      echo "Entrada conmutada de $actual a $nuevo sin reiniciar" >&2
      actual=$nuevo
    else
      mv -f /tmp/ruta.conf.anterior /tmp/ruta.conf
      echo "No se pudo conmutar a $nuevo; la ruta sigue en $actual" >&2
    fi
  done
}
vigilar &
exec nginx -g 'daemon off;'
