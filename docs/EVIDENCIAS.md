# Evidencias requeridas para el trabajo de grado

Cada evidencia debe ser una captura o archivo **real** de la ejecución. En el documento se
insertan como figuras numeradas (formato APA 7: número, título en cursiva y nota con la fuente
"Captura propia, fecha").

## Verificación del 12 de diciembre de 2026

Los [archivos de respaldo](evidencias/) corresponden a tres ensayos locales distintos y a un registro histórico de GitHub. La [guía para completar las capturas](GUIA_CAPTURAS.md) indica qué pantallas faltan y cómo ocultar datos privados.

| Prueba | Evidencia y alcance |
|---|---|
| Datos de demostración | [Estado local](evidencias/estado-local.txt), [búsqueda](evidencias/busqueda-local.png) y [ficha móvil](evidencias/ficha-movil.png). Los totales locales incluyen un cliente y un pedido anteriores. |
| Registro en un entorno desechable | [Duplicado](evidencias/correo-duplicado.png), [formulario](evidencias/crear-pedido.png), [pedido confirmado](evidencias/pedido-confirmado.png) y [accesos de Nginx](evidencias/accesos-web.txt). |
| Contratos y calidad | [Clientes](evidencias/api-clientes.png), [Pedidos](evidencias/api-pedidos.png), [pruebas de API](evidencias/pruebas-api.txt), [semilla](evidencias/pruebas-semilla.txt) e [integración](evidencias/integracion.txt). |
| V4 adaptada | [Límite por IP](evidencias/v4-limite-ip.txt): 121 consultas consecutivas desde el mismo origen. No equivale a un límite por clave. |
| V5 | [Fallo](evidencias/aislamiento.png), [recuperación](evidencias/recuperacion.png), [reinicio](evidencias/reinicio.txt), [medición inicial](evidencias/v5-aislamiento.txt), [ajuste DNS IPv4](evidencias/v5-dns-ipv4.txt) y [prueba posterior](evidencias/v5-restablecimiento.txt). |
| Conmutación local | [Secuencia de cambios](evidencias/conmutacion.txt) y [consulta en el color nuevo](evidencias/tras-conmutacion.png). |
| Monitoreo local | [Dos objetivos activos](evidencias/objetivos.png) y [cuatro paneles](evidencias/tablero.png). |
| GitHub Actions | [Extractos de la ejecución 49018004526](evidencias/actions-49018004526.txt), [captura con la cuenta oculta](evidencias/acciones-49018004526.png), [trabajos y huellas de los artefactos](evidencias/acciones-49018004526.json) y [cronología](evidencias/cronologia-actions.svg). Los trabajos de calidad pasaron, la ejecución completa falló y no hubo despliegue. |
| Consultas locales | [24 solicitudes GET](evidencias/consultas-locales.csv), [accesos de Nginx](evidencias/accesos-consultas.txt), [contadores de Prometheus](evidencias/prometheus-consultas.json) y [tiempos por ronda](evidencias/consultas-locales.svg). El [gráfico de V5](evidencias/rechazos-v5.svg) corresponde a otras solicitudes, en la instancia temporal. |

## Capturas del laboratorio local

[Clientes y pedidos](clientes-pedidos-local.png), [pedido en móvil](pedido-movil-local.png),
[objetivos de Prometheus](prometheus-objetivos-local.png) y [tablero de Grafana](grafana-local.png).
Corresponden a Docker Desktop con datos sintéticos, no al servidor ni a la medición final.

En el ensayo local de conmutación se usaron las mismas imágenes en ambos colores. Un límite
intencional de 1024 bytes en la comprobación del HTML provocó el rechazo del candidato
(`curl`, salida 63). `/_version` volvió a indicar `blue` y se conservó el cliente de prueba.
Al repetir sin el límite, `green` recuperó ese cliente y aceptó un pedido (HTTP 201).
Este ensayo no sustituye E10 ni se suma a las muestras de despliegue.

## Inventario del trabajo de grado

| ID | Evidencia | Dónde se obtiene | Sección del documento |
|---|---|---|---|
| E1 | Repositorio con la estructura del proyecto | GitHub | 7.3.4 / Anexo B |
| E2 | Grafo de una ejecución completa y exitosa del workflow | GitHub Actions | 8.3 |
| E3 | Job de calidad: pruebas aprobadas y cobertura ≥ 80 % | GitHub Actions (log) | 8.3 |
| E4 | SAST (bandit) y análisis de dependencias (pip-audit) | GitHub Actions (log) | 8.3 |
| E5 | Escaneo de la imagen con Trivy | GitHub Actions (log) | 8.3 |
| E6 | Imágenes publicadas en GHCR con etiqueta = SHA del commit | GitHub Packages | 8.3 |
| E7 | Integración: smoke test OK y reporte OWASP ZAP | GitHub Actions + artefacto | 8.3 |
| E8 | Job de despliegue: aprobación del entorno y log blue-green | GitHub Actions | 8.3 |
| E9 | Pipeline detenido por una prueba fallida (quality gate) | GitHub Actions | 8.4 |
| E10 | Rollback automático registrado | Log del job y verificación de la versión activa | 8.4 |
| E11 | Servidor en ejecución (datos sensibles ocultos) | Panel del proveedor o Dokploy | 7.3.5 |
| E12 | Contenedores y estado del proyecto de entrega | Terminal SSH | 7.3.5 |
| E13 | Color y SHA activos e historial de cambios | `/_version` en el servidor y registros de Actions | 8.3 |
| E14 | Tablero de Grafana durante una conmutación blue-green | Grafana | 8.3 |
| E15 | Objetivos de Prometheus en estado *up* | Prometheus | 8.3 |
| E16 | Historial de despliegues del entorno `produccion` | GitHub → Environments | 8.4 |
| E17 | Registro de despliegues manuales (línea base) | data/mediciones_manual.csv | 8.4 / Anexo C |
| E18 | Costo real y presupuesto configurado | Panel de facturación del proveedor | 7.3.5 |
