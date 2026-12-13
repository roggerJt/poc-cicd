# Despliegue en Dokploy: blue-green con reversión automática

Este documento describe el entorno de producción de la prueba de concepto. Sustituye el
despliegue por SSH previsto en el anexo C: el pipeline ya no necesita llaves del servidor.

## Componentes

| Elemento | Ubicación | Función |
|---|---|---|
| Servicio compose `produccion-blue-green` | Dokploy, proyecto `poc-cicd`, entorno `production` | Ejecuta [deploy/dokploy/compose.yml](../deploy/dokploy/compose.yml) con despliegue aislado y descarga forzada de imágenes. |
| Colores `blue` y `green` | Servicios `clientes-*`, `pedidos-*` y `web-*` | Cada color tiene su red. Ambos comparten los volúmenes de datos. |
| `entrada` | [deploy/entrada/](../deploy/entrada/) | Nginx que dirige `/` al color activo y expone el inactivo en `/_candidato/` solo por GET. `/_version` responde `color sha`. |
| Monitoreo | `prometheus` y `grafana` en el mismo compose | Prometheus (con autenticación básica) recolecta las cuatro instancias de API. Grafana muestra el tráfico por color y versión. |
| Dominios | Generados por Dokploy (`*.sslip.io`) con certificado de Let's Encrypt | Uno para la entrada, otro para Grafana y otro para Prometheus. Ningún puerto del servidor queda publicado. |

## Flujo del job `Despliegue blue-green`

El job se ejecuta solo en `main`, con `DEPLOY_ENABLED=true` y en el entorno `produccion`.
El script [deploy/desplegar_dokploy.sh](../deploy/desplegar_dokploy.sh):

1. Consulta `/_version` y elige como candidato el color inactivo.
2. Apunta las etiquetas `clientes:<color>`, `pedidos:<color>` y `web:<color>` de GHCR a las imágenes del commit (`:<sha>`), sin reconstruirlas.
3. Llama al webhook del servicio en Dokploy. Dokploy descarga las imágenes y recrea solo el color candidato. La ruta activa no cambia.
4. Verifica el candidato en `/_candidato/` (`/_version`, página principal y ambas colecciones).
5. Guarda la entrada vigente como `entrada:anterior`, publica `entrada:<sha>-<color>` como `entrada:activo` y vuelve a llamar al webhook.
6. Verifica la ruta pública de extremo a extremo con [tests/smoke/produccion.py](../tests/smoke/produccion.py), incluida el alta de un cliente y un pedido sintéticos.
7. Si el paso 6 falla, restaura `entrada:anterior`, vuelve a desplegar y confirma en `/_version` que responde el color y el SHA previos. El job termina en error para dejar constancia.

El color anterior sigue en ejecución después de conmutar; por eso la reversión no reconstruye
ni descarga imágenes nuevas. La reversión recupera la ruta, no las escrituras ni el esquema
de las bases, que son compartidas por ambos colores.

## Configuración inicial (una sola vez)

1. `python3 deploy/dokploy/configurar.py --https` crea el servicio compose, los tres dominios y las variables del servicio. Requiere en el entorno `DOKPLOY_HOST`, `DOKPLOY`, `PROMETHEUS_HASH`, `PROMETHEUS_PASSWORD` y `GRAFANA_PROD_PASSWORD`. El script no imprime secretos y es idempotente.
2. En GitHub: entorno `produccion` con el secreto `DOKPLOY_WEBHOOK_URL`; variables del repositorio `APP_URL` y `DEPLOY_ENABLED`.
3. Los paquetes `clientes`, `pedidos`, `web` y `entrada` de GHCR deben ser públicos para que el servidor los descargue sin credenciales. El código fuente sigue privado.

El webhook solo permite volver a desplegar este servicio: no da acceso al panel ni a otros proyectos.

## Consultas útiles

```bash
curl -fsS "$APP_URL/_version"            # color y SHA en servicio
curl -fsS "$APP_URL/_candidato/_version" # color inactivo
```
