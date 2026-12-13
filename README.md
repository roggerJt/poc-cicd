# Prueba de concepto: microservicios y CI/CD

Repositorio de la prueba de concepto (PoC) del trabajo de grado *Propuesta Tecnológica para la
Integración de Plataformas Digitales Usando Microservicios y CI/CD en el Contexto de la 4RI*
(Maestría en Gestión de Tecnología de Información, UNAD).

## Arranque local sin Kong

Desde la raíz del repositorio, con Docker Desktop en modo Linux y PowerShell:

```powershell
$env:COMPOSE_DISABLE_ENV_FILE = '1'
docker compose -f docker-compose.local.yml up --build --wait
```

En cada `up`, `seed` espera a que las dos API estén disponibles y completa un conjunto de
8 clientes y 16 pedidos ficticios antes de arrancar la web. Solo agrega registros que faltan.
No borra las bases ni sustituye los datos existentes. Es normal que `seed` termine con código 0.
La carga está excluida de CI y del despliegue remoto.

1. Abra [Clientes y pedidos](http://127.0.0.1:8100). Seleccione un cliente de demostración o pulse
   **Registrar cliente** y use un correo ficticio como `demo@example.com`.
2. Seleccione **Crear pedido**, confirme el cliente y escriba la descripción y un valor positivo.
3. Busque por nombre, número o descripción. La ficha permite pasar de un cliente a sus pedidos y volver.

Solo se publican puertos en `127.0.0.1`. No se requiere `.env` ni una cuenta de GitHub o Dokploy.
No exponga los servicios en Internet: no autentican usuarios. Use únicamente datos sintéticos.

| Componente | Función | Ubicación |
|---|---|---|
| Web | HTML, JavaScript, Tailwind CSS y Nginx. Reenvía las consultas a las API del mismo origen. | `web/` |
| [Clientes](http://127.0.0.1:8101/docs) | FastAPI y SQLite propia. El correo no se puede repetir. | `services/clientes` |
| [Pedidos](http://127.0.0.1:8102/docs) | FastAPI y SQLite propia. Consulta directamente a Clientes antes de guardar. | `services/pedidos` |
| Integración y entrega | GitHub Actions, imágenes en GHCR y despliegue blue-green en Dokploy con reversión automática. | `.github/workflows/ci-cd.yml`, `deploy/` |
| Indicadores | Extracción de ejecuciones y comparación con el proceso manual. | `scripts/` |

## Monitorización local opcional

En la misma sesión de PowerShell:

```powershell
docker compose -f docker-compose.local.yml -f docker-compose.observability.yml up -d --wait
```

En [Prometheus](http://127.0.0.1:9090/targets) compruebe que ambos objetivos estén activos.
[Grafana](http://127.0.0.1:3100/d/poc-local/poc-local-clientes-y-pedidos) permite consultar
el tablero sin iniciar sesión, solo como lector. La latencia y las tasas necesitan tráfico y varias muestras.
No se incluyen credenciales ni se configura el panel de Dokploy.

Para detener el laboratorio sin borrar las bases SQLite:

```powershell
docker compose -f docker-compose.local.yml -f docker-compose.observability.yml stop
```

## Prueba de integración aislada

Se requiere Docker Compose 2.24.4 o posterior y Python 3 en el equipo que ejecuta la prueba
(solo biblioteca estándar). En PowerShell, desde el repositorio:

```powershell
$env:COMPOSE_DISABLE_ENV_FILE = '1'
docker compose -p poc-cicd-validacion -f docker-compose.local.yml -f docker-compose.ci.yml up -d --build --wait
python -B tests/smoke/integracion.py http://127.0.0.1:18100
docker compose -p poc-cicd-validacion -f docker-compose.local.yml -f docker-compose.ci.yml down
```

Esta variante no monta las bases locales. El puerto 18100 se reserva para pruebas con datos desechables.
El archivo `docker-compose.yml` y los scripts originales con Kong se conservan como referencia histórica.
No ejecute `docker compose up` sin indicar el archivo.

## Producción en Dokploy

Cada fusión a `main` que supera calidad, integración y escaneo despliega en un servidor
administrado con Dokploy. El job conmuta entre `blue` y `green` y verifica la ruta pública.
Si falla, restaura la versión anterior. La URL pública se guarda en la variable `APP_URL`
del repositorio (`gh variable get APP_URL`). Detalles, mediciones y configuración en
[Despliegue en Dokploy](docs/DESPLIEGUE_DOKPLOY.md).

Consulte la [guía de implementación](docs/GUIA_IMPLEMENTACION.md) y el [inventario de evidencias](docs/EVIDENCIAS.md).
