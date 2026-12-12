#!/usr/bin/env bash
# Genera la configuración de Kong a partir de la plantilla.
# Variables requeridas: CLIENTES_ACTIVE, PEDIDOS_ACTIVE (blue|green),
# DEMO_API_KEY, PEDIDOS_INTERNAL_KEY. Escribe el resultado en stdout.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${CLIENTES_ACTIVE:?}" "${PEDIDOS_ACTIVE:?}" "${DEMO_API_KEY:?}" "${PEDIDOS_INTERNAL_KEY:?}"
for v in "$CLIENTES_ACTIVE" "$PEDIDOS_ACTIVE"; do
  [[ "$v" == "blue" || "$v" == "green" ]] || { echo "color inválido: $v" >&2; exit 2; }
done
sed -e "s/__CLIENTES_ACTIVE__/${CLIENTES_ACTIVE}/g" \
    -e "s/__PEDIDOS_ACTIVE__/${PEDIDOS_ACTIVE}/g" \
    -e "s/__DEMO_API_KEY__/${DEMO_API_KEY}/g" \
    -e "s/__PEDIDOS_INTERNAL_KEY__/${PEDIDOS_INTERNAL_KEY}/g" \
    gateway/kong.yml.template
