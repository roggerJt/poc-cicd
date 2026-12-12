# Evidencias requeridas para el trabajo de grado

Cada evidencia debe ser una captura o archivo **real** de la ejecución. En el documento se
insertan como figuras numeradas (formato APA 7: número, título en cursiva y nota con la fuente
"Captura propia, fecha").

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
| E10 | Rollback automático registrado | Log del job + despliegues.csv | 8.4 |
| E11 | VM vm-poc-cicd en ejecución (datos sensibles ocultos) | Portal de Azure | 7.3.5 |
| E12 | `docker compose ps` en el servidor | Terminal SSH | 7.3.5 |
| E13 | Estado de colores activos y registro de despliegues | Terminal SSH | 8.3 |
| E14 | Tablero de Grafana durante una conmutación blue-green | Grafana | 8.3 |
| E15 | Objetivos de Prometheus en estado *up* | Prometheus | 8.3 |
| E16 | Historial de despliegues del entorno `produccion` | GitHub → Environments | 8.4 |
| E17 | Registro de despliegues manuales (línea base) | data/mediciones_manual.csv | 8.4 / Anexo C |
| E18 | Costo real y presupuesto configurado | Azure Cost Management | 7.3.5 |
