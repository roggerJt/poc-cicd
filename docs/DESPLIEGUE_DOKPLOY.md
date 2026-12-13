# Despliegue en Dokploy: blue-green con reversión automática

Este documento describe el entorno de producción de la prueba de concepto. Sustituye el
despliegue por SSH previsto en el anexo C: el pipeline ya no necesita llaves del servidor.

## Componentes

| Elemento | Ubicación | Función |
|---|---|---|
| Servicio compose `produccion-blue-green` | Dokploy, proyecto `poc-cicd`, entorno `production` | Ejecuta [deploy/dokploy/compose.yml](../deploy/dokploy/compose.yml) con despliegue aislado y descarga forzada de imágenes. |
| Colores `blue` y `green` | Servicios `clientes-*`, `pedidos-*` y `web-*` | Cada color tiene su red. Ambos comparten los volúmenes de datos. |
| `entrada` | [deploy/entrada/](../deploy/entrada/) | Nginx que dirige `/` al color activo y expone el inactivo en `/_candidato/` solo por GET. `/_version` responde `color sha`. Usa la imagen `entrada:estable` y lee el color del volumen `ruta`. |
| `conmutador` | Mismo compose, imagen `entrada:activo` | Escribe el color activo en el volumen `ruta` y termina. La entrada lo detecta en un segundo y recarga nginx sin cerrar conexiones. |
| Monitoreo | `prometheus` y `grafana` en el mismo compose | Prometheus (con autenticación básica) recolecta las cuatro instancias de API. Grafana muestra el tráfico por color y versión. |
| Dominios | Generados por Dokploy (`*.sslip.io`) con certificado de Let's Encrypt | Uno para la entrada, otro para Grafana y otro para Prometheus. Ningún puerto del servidor queda publicado. |

## Flujo del job `Despliegue blue-green`

El job se ejecuta solo en `main`, con `DEPLOY_ENABLED=true` y en el entorno `produccion`, que
exige la aprobación de un revisor antes de empezar y solo admite despliegues desde `main`.
El script [deploy/desplegar_dokploy.sh](../deploy/desplegar_dokploy.sh):

1. Consulta `/_version` y elige como candidato el color inactivo.
2. Apunta las etiquetas `clientes:<color>`, `pedidos:<color>` y `web:<color>` de GHCR a las imágenes del commit (`:<sha>`), sin reconstruirlas.
3. Llama al webhook del servicio en Dokploy. Dokploy descarga las imágenes y recrea solo el color candidato. La ruta activa no cambia.
4. Verifica el candidato en `/_candidato/` (`/_version`, página principal y ambas colecciones).
5. Publica `entrada:<sha>-<color nuevo>` como `entrada:activo` y vuelve a llamar al webhook. Dokploy solo recrea el `conmutador`; la entrada no se reinicia.
6. Verifica la ruta pública de extremo a extremo con [tests/smoke/produccion.py](../tests/smoke/produccion.py), incluida el alta de un cliente y un pedido sintéticos.
7. Si el paso 6 falla, apunta `entrada:activo` a `entrada:anterior` (el conmutador del color previo), vuelve a desplegar y confirma en `/_version` que responde el color y el SHA previos. El job termina en error para dejar constancia.

Antes del paso 3, el script compara las capas de `entrada:<sha>` con las de `entrada:estable`.
Solo si cambian (por ejemplo, otra configuración de nginx) actualiza `entrada:estable`, guarda
la previa como `entrada:estable-anterior` y, además de verificar el candidato, verifica
completa la ruta activa antes de conmutar. Si algo falla, restaura la entrada estable previa.

Las verificaciones de los pasos 4 y 6 reintentan hasta seis veces, cada 5 s, solo los fallos
transitorios: 404, 429, 5xx o errores de red (salida 75 de `produccion.py`). Aparecen mientras
arrancan las API del color nuevo o Traefik registra la entrada recreada. Un fallo definitivo,
como 403 o 422, pasa de inmediato al paso 7.

El color anterior sigue en ejecución después de conmutar; por eso la reversión no reconstruye
ni descarga imágenes nuevas. La reversión recupera la ruta, no las escrituras ni el esquema
de las bases, que son compartidas por ambos colores. Cada verificación pública deja en
producción un cliente y un pedido sintéticos con el prefijo «Verificación». Desde el PR #13
llegan con la cabecera `X-Verificacion: 1`: las API los guardan marcados y los excluyen de los
listados de la demostración (se consultan con `?incluir_verificacion=true`). La migración que
agrega la marca es compatible con el color anterior y marca también los registros de las
verificaciones previas.

## Ventana sin servicio al conmutar

Hasta el despliegue de `0e06121`, Dokploy recreaba el contenedor `entrada` en cada
conmutación, y Traefik solo lo enruta cuando está sano. Mientras tanto respondía 404 o 502.
Con un generador de consultas GET continuo se midió esa ventana:

| Conmutación (13-12-2026, UTC) | Muestreo | Solicitudes fallidas | Ventana estimada |
|---|---|---|---|
| 02:22, blue → green, comprobación de salud cada 5 s | cada 2 s | 3 (404) | 6,7 s |
| 02:29 y 02:30, ensayo E10 y reversión, cada 5 s | cada 2 s | 2 + 2 (404) | 4,5 s cada una |
| 02:38, green → blue, `--start-interval=1s` | cada 1 s | 1 (404) | 1,3 s |
| 02:43, blue → green, `--start-interval=1s` | cada 1 s | 2 (502 y 404) | 2,5 s |
| 03:00, green → blue, `--start-interval=1s` | cada 1 s | 2 (404) | 2,5 s |

La ventana se mide desde el primer fallo hasta la primera respuesta correcta y está acotada por
el intervalo de muestreo. Disponibilidad total: 99,25 % (1194 solicitudes cada 2 s, 9 fallidas)
y 99,70 % (1661 solicitudes cada 1 s, 5 fallidas).

Para eliminar la ventana, la entrada ya no se recrea al conmutar. Su imagen (`entrada:estable`)
solo cambia cuando cambian sus capas. El color activo viaja en la imagen del servicio
`conmutador`, que escribe `/ruta/activo` en un volumen compartido y termina. La entrada revisa
ese archivo cada segundo, regenera su ruta y ejecuta `nginx -s reload`, que atiende las
conexiones nuevas con la configuración nueva sin cerrar las que están en curso. En una prueba
local con cuatro clientes concurrentes y tres conmutaciones se completaron 10 788 solicitudes
sin ningún fallo.

El primer despliegue con este mecanismo recrea la entrada una vez (cambio de imagen) y requiere
aplicar antes el compose nuevo con `configurar.py`.

Resultado en producción, con el mismo generador GET cada 0,5 s:

| Despliegue (13-12-2026, UTC) | Mecanismo | Solicitudes en la ventana del despliegue | Fallidas |
|---|---|---|---|
| 04:44, `0e06121` (PR #11), blue → green | Recrea la entrada | 68 | 3 (404) en la conmutación |
| 04:51, `29e24af` (PR #12), green → blue | Transición: la entrada se recrea una vez en la fase de candidato | 80 | 5 (502 y 404) en la recreación; 0 en la conmutación |
| 04:57, `682cccc` (PR #13), blue → green | Sin recrear la entrada | 79 | 0 |
| 18:54, `b58e821` (PR #14), green → blue | Sin recrear la entrada | 309 | 0 (100 %) |

Durante el despliegue de `682cccc` corrían a la vez tres generadores desde la misma IP; las
respuestas 429 de ese lapso son del límite de 120 solicitudes por minuto de la web y no se
cuentan como fallos del despliegue.

## Despliegues registrados el 13 de diciembre de 2026

| Ejecución | Commit | Resultado | Color | Job de despliegue | Observación |
|---|---|---|---|---|---|
| 49054771191 | `69c4a3d` | Éxito | blue (primero) | 88 s | Sin color anterior. |
| 49055621843 | `e491aff` | Éxito | blue → green | 58 s | Conmutación en 13 s. |
| 49056216198 | `7e17685` | Fallo (ensayo E10) | green → blue → green | 90 s | La verificación pública recibió 403 en el alta; ruta restaurada en 12 s. |
| 49057066201 | `66b1d08` | Éxito | green → blue | 57 s | Conmutación en 13 s. |
| 49057495674 | `f4042af` | Éxito | blue → green | 53 s | Conmutación en 11 s. |
| 49058876704 | `24e6358` | Éxito | green → blue | 63 s | Primero con aprobación del entorno (02:59:34 UTC). Conmutación en 13 s; Grafana recreado con el tablero corregido. |
| 49067779407 | `0e06121` | Éxito | blue → green | 42 s | PR #11: cabeceras COOP/COEP/CORP/Permissions-Policy y escrituras solo JSON. ZAP: 4 alertas bajas → 0. |
| 49068340186 | `29e24af` | Éxito | green → blue | 58 s | PR #12: conmutación sin recrear la entrada (transición, compose aplicado antes de aprobar). Conmutación en 10 s. |
| 49068837248 | `682cccc` | Éxito | blue → green | 61 s | PR #13: datos de verificación separados de la demostración. Conmutación en 11 s, sin fallos. |
| 49069283982 | `b58e821` | Éxito | green → blue | 66 s | PR #14: la verificación exige las cabeceras de seguridad. Conmutación en 11 s, sin fallos. |

Con 10 despliegues reales, el tiempo de ciclo activo (inicio del workflow a fin del despliegue)
fue de 241 a 304 s, mediana 271,5 s; la tasa de fallo de cambio, 1 de 10 (ensayo E10), y la
restauración, 12 s. El run 49069283982 esperó 13 h 51 min la aprobación por una interrupción de
la sesión: su ciclo activo (276 s) excluye esa espera. Los datos se
obtienen con `python scripts/metricas_dora.py --repo roggerJt/poc-cicd --desde 2026-12-13`.

## Configuración inicial (una sola vez)

1. `python3 deploy/dokploy/configurar.py --https` crea el servicio compose, los tres dominios y las variables del servicio. Requiere en el entorno `DOKPLOY_HOST`, `DOKPLOY`, `PROMETHEUS_HASH`, `PROMETHEUS_PASSWORD` y `GRAFANA_PROD_PASSWORD`. El script no imprime secretos y es idempotente.
2. En GitHub: entorno `produccion` con el secreto `DOKPLOY_WEBHOOK_URL`, revisor obligatorio, política de rama `main` y sin excepción para administradores; variables del repositorio `APP_URL` y `DEPLOY_ENABLED`. Las reglas de protección de entornos están disponibles sin costo porque el repositorio es público.
3. Los paquetes `clientes`, `pedidos`, `web` y `entrada` de GHCR deben ser públicos para que el servidor los descargue sin credenciales. Ni el repositorio ni las imágenes contienen secretos: los valores viven en el entorno de GitHub y en el servicio de Dokploy.

El webhook solo permite volver a desplegar este servicio: no da acceso al panel ni a otros proyectos.

Los cambios en `deploy/dokploy/` (compose, Prometheus o el tablero de Grafana) no viajan con
las imágenes: se aplican con `configurar.py` y entran en vigor en el siguiente despliegue.
Compose no recrea un contenedor cuando solo cambia el contenido de un config, así que
`empaquetar.py` pone en `prometheus` y `grafana` la etiqueta `poc-cicd.configuracion` con una
huella de todos los configs; al cambiar la huella, ambos servicios se recrean.
Antes de aplicarlos conviene comparar el compose generado por `empaquetar.py` con el que
devuelve `compose.one`.

## Consultas útiles

```bash
curl -fsS "$APP_URL/_version"            # color y SHA en servicio
curl -fsS "$APP_URL/_candidato/_version" # color inactivo
```
