# Guía de implementación de la prueba de concepto CI/CD

La [ejecución local](../README.md) no requiere claves. Use únicamente datos sintéticos.
No confunda los ensayos en Docker Desktop con los resultados del servidor ni con ejecuciones de GitHub Actions.

## 1. Repositorio y permisos

1. Compruebe que Git no incluya `.env` ni `deploy/.env`. Si alguna credencial llegó al historial,
   revóquela o rótela antes de publicar. Ignorar un archivo no borra versiones anteriores.
2. Trabaje en una rama y abra un pull request a `main`. No inserte credenciales en la web,
   los archivos de Compose, el código ni las capturas. **E1**.
3. Mantenga el permiso predeterminado de Actions en lectura. Solo `construccion` solicita
   `packages: write`. GitHub genera `GITHUB_TOKEN` para cada trabajo.
4. Si el plan lo permite, proteja `main` con revisión y comprobaciones obligatorias de calidad,
   integración y construcción. Verifique el presupuesto de Actions y GHCR antes de ejecutar en un repositorio privado.

## 2. Validación y publicación de imágenes

- `calidad`: Ruff, pruebas con cobertura mínima del 80 %, Bandit y auditoría de dependencias
  para Clientes y Pedidos. Conserve los informes de ambos servicios (**E3, E4**).
- `integracion`: rechaza archivos de entorno rastreados, levanta la web y ambas API con bases
  efímeras, ejecuta `tests/smoke/integracion.py` y genera el informe informativo de ZAP (**E7**).
- `construccion`: construye web, clientes y pedidos; Trivy bloquea cada imagen con hallazgos altos
  o críticos corregibles (**E5**). Solo un `push` a `main` publica imágenes por SHA en GHCR (**E6**).
  Un pull request o una ejecución manual no publica ni despliega.
- `despliegue`: solo se ejecuta tras la construcción correcta de las tres imágenes, con un `push`
  a `main` y la variable del repositorio `DEPLOY_ENABLED` igual a `true`. Deje la variable ausente
  hasta verificar el servidor y sus permisos. El grafo completo se registra como **E2** solo cuando se haya ejecutado.

## 3. Servidor administrado con Dokploy

Dokploy administra el host. No conecte un segundo despliegue automático al repositorio.
La automatización la ejecuta GitHub Actions por SSH; no utiliza la contraseña ni el token del panel.

1. Verifique el destino y el coste con el propietario del servidor. Documente el proveedor y presupuesto
   reales (**E11, E18**). No aprovisione una segunda máquina para seguir la referencia original a Azure.
2. En un servidor Linux autorizado, reserve `/opt/poc-cicd` para el proyecto, con acceso restringido
   al usuario de despliegue. Se requieren Bash, tar, curl y Docker con Compose. El acceso al motor de Docker
   implica privilegios elevados. Limite el acceso SSH y verifique que el ejecutor pueda llegar al host.
3. Si las imágenes son privadas, autorice solo la descarga en el servidor con un gestor de credenciales
   y acceso de lectura a los tres paquetes (`read:packages` para un token clásico). No reutilice una clave personal de escritura.
4. En *Settings → Environments* de GitHub configure `produccion`, restrinja las ramas a `main` y active
   la revisión previa si está disponible. Use una llave exclusiva y guarde `DEPLOY_SSH_KEY`, `DEPLOY_USER`,
   `DEPLOY_HOST` y `DEPLOY_KNOWN_HOSTS` como secretos del entorno. Verifique la identidad del host por
   un canal independiente. El host es un nombre DNS o una IPv4 sin protocolo ni puerto. Se usa SSH en el puerto 22.
5. Antes de habilitar la entrega, confirme el respaldo de los datos y que `127.0.0.1:18180` esté libre.
   No publique este puerto ni las API: la aplicación no tiene inicio de sesión. Para una demostración privada
   utilice un túnel SSH autorizado. El acceso público requiere autenticación y TLS independientes.

## 4. Conmutación, recuperación y evidencias

Actions transfiere únicamente `deploy/release.yml` y `deploy/publicar.sh`. El script inicia la versión
inactiva en una red independiente. Cada color contiene la web y sus dos servicios. Las bases SQLite
se conservan por servicio y son compartidas entre colores: no ejecute migraciones incompatibles.

Las consultas de lectura comprueban la web y ambas colecciones antes de cambiar la ruta de entrada.
Tras la recarga de Nginx se verifican `/_version` y las tres rutas. Si falla la comprobación se restaura
la configuración anterior. En el primer arranque todavía no existe una versión operativa a la cual volver.
Revertir el tráfico no deshace escrituras ni cambios de esquema.

- Compruebe en el servidor el proyecto `poc-cicd-release` con `docker ps --filter label=com.docker.compose.project=poc-cicd-release`
  y `curl -fsS http://127.0.0.1:18180/_version`. Guarde la aprobación, los registros y el historial (**E8, E12, E13, E16**).
- Pruebe un rechazo de calidad y una reversión únicamente en un laboratorio aislado, nunca introduciendo
  un fallo en producción (**E9, E10**). El límite en la web se aplica por IP con tolerancia a ráfagas;
  `X-Correlation-ID` identifica la petición en Nginx. No equivale a autenticación por clave ni a trazabilidad distribuida.
- La monitorización del README es local. **E14 y E15** requieren comprobar los objetivos y las series reales
  del entorno medido. El tablero local no demuestra una conmutación en el servidor.

## 5. Medición de indicadores

Compare al menos diez intentos de despliegue por modalidad sobre el mismo servidor y con cambios
comparables de Clientes, Pedidos y Web. Antes de medir, acuerde periodos de observación de igual duración,
criterios de fallo y quién verificará la versión activa. No mezcle ensayos locales ni fallos provocados.

1. En un árbol limpio del commit autorizado, justo al iniciar las pruebas, ejecute en Bash
   `bash scripts/despliegue_manual_cronometrado.sh conjunto "$(git rev-parse HEAD)"` (**E17**).
   El instrumento no despliega. Realice cada paso manualmente en otra terminal. Responda `o` si terminó bien
   o `f` para detener el intento. Si falla el candidato, mantenga o restaure la ruta anterior antes de continuar.
2. Registre como `no_desplegado` un bloqueo previo al intento en el servidor, `fallo` una entrega que requirió
   corrección o reversión y `exito` la entrega verificada sin correcciones. Los modos `clientes` y `pedidos`
   son históricos y escriben archivos separados, excluidos del análisis. No añada datos privados a las notas.
3. Contraste cada resultado automático con el registro del trabajo y la versión activa. El estado del trabajo
   por sí solo no detecta una reversión posterior. Registre los incidentes y su recuperación en UTC.
   El ciclo comienza con el proceso, no con el commit. El tiempo desde el commit solo aplica a éxitos.
4. La frecuencia cuenta éxitos por día entre el primer y el último intento de cada serie, incluidos ambos días.
   Si los periodos efectivos no son equivalentes, no interprete esa comparación. La media de cobertura de líneas
   del CSV no sustituye el umbral por servicio de `pytest-cov`, que incluye ramas.

Para la extracción, proporcione `GITHUB_TOKEN` solo al proceso de `scripts/metricas_dora.py` con permiso
de lectura de Actions. Use `--repo`, `--desde` y una salida nueva con `--salida` para conservar resultados
previos. Separe los casos `no_desplegado` de los despliegues efectivos. No complete las tablas académicas
hasta validar las mediciones, incidentes y evidencias de [E1 a E18](EVIDENCIAS.md).
