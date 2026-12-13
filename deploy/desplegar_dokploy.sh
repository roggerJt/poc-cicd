#!/usr/bin/env bash
# Despliegue blue-green en Dokploy, ejecutado por el job de despliegue de GitHub Actions.
#  1. La versión nueva se etiqueta en el color inactivo y Dokploy recrea solo esos contenedores.
#  2. El candidato se verifica por /_candidato/ (solo lectura); la ruta activa no cambia.
#  3. Se conmuta al color nuevo y se verifica de extremo a extremo, con una escritura.
#  4. Si esa verificación falla, se restaura la entrada anterior (reversión automática).
# Las etiquetas blue, green, activo y estable son punteros; las imágenes por SHA no se modifican.
# Conmutar solo recrea el servicio conmutador (entrada:activo), que escribe el color en un volumen;
# la entrada (entrada:estable) recarga nginx sin cerrar conexiones y no se recrea.
set -euo pipefail

: "${REGISTRY:?registro, p. ej. ghcr.io/propietario/poc-cicd}"
: "${VERSION:?SHA completo del commit}"
: "${APP_URL:?URL pública de la entrada}"
: "${DOKPLOY_WEBHOOK_URL:?webhook del servicio compose en Dokploy}"
if [[ ! $REGISTRY =~ ^[a-z0-9._/-]+$ || ! $VERSION =~ ^[a-f0-9]{40}$ || ! $APP_URL =~ ^https?://[A-Za-z0-9.-]+(:[0-9]+)?$ ]]; then
  echo 'Parámetros no válidos' >&2
  exit 2
fi
ESPERA_S=${ESPERA_S:-300}
VERIFICAR=(python3 "$(dirname "$0")/../tests/smoke/produccion.py" "$APP_URL")

# Las API de un color recién creado pueden tardar unos segundos más que /_version.
# Solo se reintentan los fallos transitorios (salida 75: 404, 429, 5xx o red);
# un fallo definitivo (p. ej. 403 o 422) se informa de inmediato.
verificar() {
  local intento estado
  for intento in 1 2 3 4 5 6; do
    "${VERIFICAR[@]}" "$@" && return 0
    estado=$?
    if ((estado != 75)); then
      log 'Fallo definitivo de la verificación'
      return 1
    fi
    log "Verificación no superada (intento $intento/6)"
    sleep 5
  done
  return 1
}
log() { printf '[%s] %s\n' "$(date -u +%FT%TZ)" "$*"; }
resumen() { if [[ -n ${GITHUB_STEP_SUMMARY:-} ]]; then printf '%s\n' "$@" >> "$GITHUB_STEP_SUMMARY"; fi; }
# etiquetar <imagen> <etiqueta origen> <etiqueta destino>
etiquetar() { docker buildx imagetools create --tag "$REGISTRY/$1:$3" "$REGISTRY/$1:$2" > /dev/null; }
disparar() { curl -fsS -o /dev/null -X POST --max-time 30 --retry 3 --retry-all-errors "$DOKPLOY_WEBHOOK_URL"; }
consultar() { curl -fsS --max-time 5 "$1" 2> /dev/null || true; }
esperar() { # esperar <url> <respuesta esperada>
  local fin=$((SECONDS + ESPERA_S))
  while ((SECONDS < fin)); do
    [[ $(consultar "$1") == "$2" ]] && return 0
    sleep 3
  done
  return 1
}

inicio=$SECONDS
anterior=$(consultar "$APP_URL/_version")
case "${anterior%% *}" in
  blue) nuevo=green ;;
  green) nuevo=blue ;;
  *) anterior='' nuevo=blue ;;
esac
log "Preparando $VERSION en $nuevo (anterior: ${anterior:-ninguno})"
resumen "### Despliegue blue-green ${VERSION::7}" "" "| Dato | Valor |" "|---|---|" \
  "| Anterior | ${anterior:-ninguno} |" "| Candidato | $nuevo ${VERSION::7} |"

for imagen in clientes pedidos web; do etiquetar "$imagen" "$VERSION" "$nuevo"; done
# Variantes de la entrada que fijan un color: el servicio conmutador ejecuta la que apunta activo.
conmutador() {
  printf 'FROM %s\nENV ACTIVO=%s\n' "$REGISTRY/entrada:$VERSION" "$1" |
    docker buildx build --quiet --push --provenance=false --tag "$REGISTRY/entrada:$VERSION-$1" - > /dev/null
}
respaldo=${anterior%% *}
conmutador "$nuevo"
if [[ -n $respaldo ]]; then conmutador "$respaldo"; fi

# La entrada estable solo cambia si cambia su sistema de archivos (capas); si no, Dokploy no la
# recrea. Su color de respaldo, por si falta el archivo del volumen, es el que está activo ahora.
capas() { docker buildx imagetools inspect --format '{{json .Image.RootFS}}' "$REGISTRY/entrada:$1" 2> /dev/null || true; }
estable_cambio=''
if [[ $(capas "$VERSION") != "$(capas estable)" ]]; then
  if [[ -n $(capas estable) ]]; then
    etiquetar entrada estable estable-anterior
    estable_cambio=si
  fi
  printf 'FROM %s\nENV ACTIVO=%s\n' "$REGISTRY/entrada:$VERSION" "${respaldo:-$nuevo}" |
    docker buildx build --quiet --push --provenance=false --tag "$REGISTRY/entrada:estable" - > /dev/null
  log 'Entrada estable actualizada: Dokploy la recreará en este despliegue'
  resumen "| Entrada estable | actualizada (se recrea una vez) |"
fi
# Si la entrada estable cambió y algo falla, se restaura la anterior y se vuelve a desplegar.
deshacer_estable() {
  if [[ -n $estable_cambio ]]; then
    etiquetar entrada estable-anterior estable
    disparar
    log 'Entrada estable restaurada'
  fi
}

if [[ -z $anterior ]]; then
  # Primer despliegue: ambos colores parten de la misma versión y la entrada apunta a blue.
  for imagen in clientes pedidos web; do etiquetar "$imagen" "$VERSION" green; done
  etiquetar entrada "$VERSION-$nuevo" activo
  disparar
  esperar "$APP_URL/_version" "$nuevo $VERSION" || { log 'La primera versión no respondió'; exit 1; }
  verificar || { log 'La primera versión no superó la verificación'; exit 1; }
  log "Versión activa: $nuevo $VERSION (primer despliegue, $((SECONDS - inicio)) s)"
  resumen "| Resultado | primer despliegue en $nuevo |" "| Duración | $((SECONDS - inicio)) s |"
  exit 0
fi

# Mientras se prepara el candidato, el conmutador mantiene el color actual.
etiquetar entrada "$VERSION-$respaldo" anterior
etiquetar entrada anterior activo
disparar
if ! esperar "$APP_URL/_candidato/_version" "$nuevo $VERSION"; then
  log "El candidato $nuevo no respondió; la ruta activa sigue en $anterior"
  resumen "| Resultado | candidato sin respuesta, sin conmutar |"
  deshacer_estable
  exit 1
fi
if ! verificar --candidato; then
  log "El candidato no superó la verificación; la ruta activa sigue en $anterior"
  resumen "| Resultado | candidato rechazado, sin conmutar |"
  deshacer_estable
  exit 1
fi
# Una entrada estable nueva ya sirve la ruta activa: se verifica completa antes de conmutar.
if [[ -n $estable_cambio ]] && ! verificar; then
  log "La entrada estable nueva no superó la verificación; se restaura sin conmutar"
  resumen "| Resultado | entrada estable rechazada, sin conmutar |"
  deshacer_estable
  exit 1
fi

log "Candidato verificado; conmutando la entrada a $nuevo"
conmutacion=$SECONDS
etiquetar entrada "$VERSION-$nuevo" activo
disparar
if esperar "$APP_URL/_version" "$nuevo $VERSION" && verificar; then
  log "Versión activa: $nuevo $VERSION (conmutación $((SECONDS - conmutacion)) s, total $((SECONDS - inicio)) s)"
  resumen "| Resultado | activa |" "| Conmutación | $((SECONDS - conmutacion)) s |" "| Duración total | $((SECONDS - inicio)) s |"
  exit 0
fi

fallo=$SECONDS
log 'Fallo de conmutación: restaurando la ruta anterior'
etiquetar entrada anterior activo
if [[ -n $estable_cambio ]]; then etiquetar entrada estable-anterior estable; fi
disparar
if esperar "$APP_URL/_version" "$anterior"; then
  log "Ruta restaurada: $anterior (reversión en $((SECONDS - fallo)) s)"
  resumen "| Resultado | reversión automática a $anterior |" "| Tiempo de reversión | $((SECONDS - fallo)) s |"
else
  log 'No se pudo confirmar la restauración de la ruta anterior'
  resumen "| Resultado | reversión sin confirmar |"
fi
exit 1
