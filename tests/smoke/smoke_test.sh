#!/usr/bin/env bash
# Pruebas de humo extremo a extremo a través del API Gateway.
# Uso: tests/smoke/smoke_test.sh <url_base_gateway> <api_key>
set -euo pipefail
BASE="${1:?url base}"; KEY="${2:?api key}"
fail() { echo "SMOKE FALLIDO: $*" >&2; exit 1; }
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
json_field() { python3 -c "import json,sys; print(json.load(sys.stdin)['$1'])"; }

# 1. Sin credencial el gateway debe rechazar (401)
[[ "$(code "$BASE/api/v1/clientes")" == "401" ]] || fail "se esperaba 401 sin apikey"

# 2. Alta y consulta de cliente
EMAIL="smoke-$(date +%s%N)@example.com"
RESP="$(curl -fsS -X POST "$BASE/api/v1/clientes" -H "apikey: $KEY" \
        -H 'Content-Type: application/json' -d "{\"nombre\":\"Smoke Test\",\"email\":\"$EMAIL\"}")" \
        || fail "POST cliente"
CID="$(echo "$RESP" | json_field id)"
[[ "$(code -H "apikey: $KEY" "$BASE/api/v1/clientes/$CID")" == "200" ]] || fail "GET cliente"

# 3. Pedido válido (pedidos -> gateway -> clientes)
[[ "$(code -X POST "$BASE/api/v1/pedidos" -H "apikey: $KEY" -H 'Content-Type: application/json' \
      -d "{\"cliente_id\":$CID,\"descripcion\":\"smoke\",\"valor\":1}")" == "201" ]] || fail "POST pedido válido"

# 4. Pedido con cliente inexistente debe ser rechazado (422)
[[ "$(code -X POST "$BASE/api/v1/pedidos" -H "apikey: $KEY" -H 'Content-Type: application/json' \
      -d '{"cliente_id":999999999,"descripcion":"x","valor":1}')" == "422" ]] || fail "validación de cliente"

# 5. Cabecera de trazabilidad inyectada por el gateway
curl -fsS -D - -o /dev/null -H "apikey: $KEY" "$BASE/api/v1/clientes" | grep -qi '^x-correlation-id:' \
  || fail "falta X-Correlation-ID"

echo "SMOKE OK"
