# Prueba de concepto: microservicios + API Management + CI/CD

Repositorio de la prueba de concepto (PoC) del trabajo de grado *Propuesta Tecnológica para la
Integración de Plataformas Digitales Usando Microservicios y CI/CD en el Contexto de la 4RI*
(Maestría en Gestión de Tecnología de Información, UNAD).

## Componentes

| Componente | Tecnología | Ubicación |
|---|---|---|
| Microservicio clientes | Python 3.12 + FastAPI + SQLite propia | `services/clientes` |
| Microservicio pedidos (consume clientes vía gateway) | Python 3.12 + FastAPI + SQLite propia | `services/pedidos` |
| API Gateway (autenticación por API key, rate limiting, correlation-id, métricas) | Kong 3.7 DB-less | `gateway/` |
| Pipeline CI/CD | GitHub Actions | `.github/workflows/ci-cd.yml` |
| Registro de artefactos | GitHub Container Registry (GHCR) | — |
| Despliegue progresivo blue-green con rollback automático | Bash + Docker Compose + Admin API de Kong | `deploy/` |
| Observabilidad | Prometheus 2.54 + Grafana 11.2 | `observability/` |
| Medición de indicadores | Python (API de GitHub) | `scripts/` |

## Ejecución local de las pruebas

```bash
cd services/clientes   # o services/pedidos
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && pytest --cov --cov-fail-under=80 && bandit -r app -ll && pip-audit -r requirements.txt
```

La guía completa de implementación en la nube, la configuración de secretos y la captura de
evidencias está en `docs/GUIA_IMPLEMENTACION.md`; la lista de evidencias exigidas por el trabajo
de grado está en `docs/EVIDENCIAS.md`.
