# Guía de implementación de la prueba de concepto CI/CD

Esta guía describe, en orden, las actividades necesarias para poner en funcionamiento el
entorno CI/CD y obtener las evidencias que exige el objetivo específico 3. Cada paso indica la
evidencia (E#) que debe capturarse; la lista completa está en `EVIDENCIAS.md`.

> Regla de integridad: toda captura, registro o cifra incluida en el documento de grado debe
> provenir de la ejecución real de estos pasos. No se deben usar valores simulados.

## 1. Requisitos e infraestructura seleccionada

- Cuenta de GitHub (el plan gratuito incluye minutos de GitHub Actions y GHCR para repositorios públicos).
- **Proveedor de nube: Microsoft Azure, oferta Azure for Students** (USD 100 de crédito por 12 meses,
  sin tarjeta de crédito, activación con el correo institucional @unad.edu.co; renovable mientras
  se mantenga la condición de estudiante). Verifique las condiciones vigentes en
  https://azure.microsoft.com/free/students antes de activarla.
- **Máquina virtual:** Standard_B2ls_v2 (2 vCPU, 4 GiB RAM, x64), Ubuntu Server 24.04 LTS, disco de 30 GB,
  región **East US 2** (precio de lista aprox. USD 0,0416/h ≈ USD 30,4/mes encendida 24/7; con apagado
  automático nocturno el consumo baja aproximadamente a la mitad). Azure no tiene región en Colombia;
  East US 2 es de las regiones más económicas y con menor latencia desde el país.
- **Datos:** la PoC usa exclusivamente datos sintéticos. No cargue datos personales reales: su
  almacenamiento fuera de Colombia constituiría transferencia internacional en los términos de la
  Ley 1581 de 2012.
- Reglas del grupo de seguridad de red (NSG): puerto 22 solo desde su IP y puerto 8000 (gateway).
  No exponga 8001, 9090 ni 3000: se consultan mediante túnel SSH.

### Creación de la VM con Azure CLI

```bash
az login
az group create -n rg-poc-cicd -l eastus2
az vm create -g rg-poc-cicd -n vm-poc-cicd --image Ubuntu2404 --size Standard_B2ls_v2 \
  --admin-username azureuser --generate-ssh-keys --public-ip-sku Standard --os-disk-size-gb 30
az vm open-port -g rg-poc-cicd -n vm-poc-cicd --port 8000 --priority 1010
# Restringir SSH a su IP pública actual
az network nsg rule update -g rg-poc-cicd --nsg-name vm-poc-cicdNSG -n default-allow-ssh \
  --source-address-prefixes "$(curl -s https://ifconfig.me)/32"
# Apagado automático 04:00 UTC (23:00 hora de Colombia) para cuidar el crédito
az vm auto-shutdown -g rg-poc-cicd -n vm-poc-cicd --time 0400
```

Configure además en *Cost Management → Budgets* un presupuesto de USD 25/mes con alertas al 50 %,
80 % y 100 % **(E18)**. Al terminar el proyecto elimine todo con `az group delete -n rg-poc-cicd`.

## 2. Repositorio

1. Cree un repositorio (p. ej. `poc-cicd`) y suba el contenido de esta carpeta a la rama `main`. **(E1)**
2. En *Settings → Actions → General* habilite *Read and write permissions* para `GITHUB_TOKEN`
   (necesario para publicar en GHCR).
3. Proteja la rama `main` exigiendo que los jobs `calidad` e `integracion` pasen antes de fusionar.

## 3. Servidor en la nube

```bash
# En la VM: ssh azureuser@<IP_VM>
sudo apt-get update && sudo apt-get install -y ca-certificates curl git
curl -fsSL https://get.docker.com | sudo sh          # Docker Engine + plugin compose
sudo usermod -aG docker "$USER" && newgrp docker
sudo mkdir -p /opt/poc-cicd && sudo chown "$USER" /opt/poc-cicd
git clone https://github.com/<usuario>/poc-cicd.git /opt/poc-cicd
cd /opt/poc-cicd
cp deploy/.env.example deploy/.env
# Edite deploy/.env: REGISTRY=ghcr.io/<usuario-en-minúsculas>/poc-cicd y claves aleatorias (openssl rand -hex 24)
chmod 600 deploy/.env
# Si los paquetes de GHCR son privados:
echo "<PAT con read:packages>" | docker login ghcr.io -u <usuario> --password-stdin
./deploy/bootstrap.sh
```

Capture en el portal de Azure la VM en ejecución (nombre, región, tamaño, sistema operativo; oculte la IP
pública y el identificador de suscripción) **(E11)**.

## 4. Secretos y entorno de despliegue en GitHub

1. Genere un par de llaves exclusivo para despliegue: `ssh-keygen -t ed25519 -f deploy_key -N ""`.
   Agregue `deploy_key.pub` a `~/.ssh/authorized_keys` del usuario de la VM.
2. Obtenga la huella del servidor: `ssh-keyscan -t ed25519 <IP_VM>` y verifíquela contra la consola.
3. En *Settings → Environments* cree el entorno `produccion`, opcionalmente con revisores
   requeridos (aprobación manual), y defina:
   - Secretos: `DEPLOY_SSH_KEY` (contenido de `deploy_key`), `DEPLOY_KNOWN_HOSTS`
     (salida de ssh-keyscan), `DEPLOY_USER`, `DEPLOY_HOST`.
   - Variable: `PUBLIC_GATEWAY_URL` = `http://<IP_VM>:8000`.

## 5. Primera ejecución del pipeline

1. Haga un cambio menor y `git push` a `main`.
2. Verifique en *Actions* que se ejecuten `calidad` → `construccion` + `integracion` → `despliegue`.
   Capture el grafo completo **(E2)** y el detalle de cada job **(E3–E8)**.
3. En el servidor: `docker compose ps` **(E12)** y `cat deploy/state/*.active deploy/state/despliegues.csv` **(E13)**.
4. Abra Grafana con un túnel `ssh -L 3000:localhost:3000 usuario@IP_VM` → http://localhost:3000
   y capture el tablero *PoC CI/CD* durante un despliegue **(E14)**; en Prometheus
   (`ssh -L 9090:localhost:9090 …`) capture *Status → Targets* **(E15)**.

## 6. Pruebas de los mecanismos de control

- **Quality gate**: en una rama, modifique una prueba para que falle y abra un pull request.
  El pipeline debe detenerse en `calidad` sin construir ni desplegar **(E9)**.
- **Rollback automático**: introduzca en una rama de prueba un cambio que rompa el contrato
  (p. ej. que `POST /api/v1/clientes` responda 500), fusiónelo de forma controlada y verifique que
  `blue_green.sh` revierta el tráfico al color anterior y registre `rollback` **(E10)**.
  Revierta el commit después.
- **Rate limiting**: ejecute más de 120 solicitudes por minuto con la misma API key y
  verifique respuestas 429.

## 7. Medición de indicadores (validación)

1. **Línea base (modelo tradicional)**: realice al menos 10 despliegues manuales del mismo servicio
   con `scripts/despliegue_manual_cronometrado.sh <servicio> <sha>` **(E17)**.
2. **Modelo propuesto**: realice al menos 10 cambios desplegados por el pipeline. Luego:
   ```bash
   export GITHUB_TOKEN=<token de solo lectura>
   python scripts/metricas_dora.py --repo <usuario>/poc-cicd --desde AAAA-MM-DD
   ```
3. Registre cada incidente (falla en producción) en `data/incidentes.csv` con su hora de
   inicio y de restablecimiento, para calcular el MTTR.
4. Descargue los artefactos `reportes-*` del último pipeline y copie los `coverage.xml` en
   `services/<servicio>/`.
5. Genere tabla y figuras: `pip install -r scripts/requirements.txt && python scripts/graficas_comparativas.py`.
6. Traslade `data/resumen_indicadores.csv` a la tabla de resultados del documento y las figuras
   de `data/figuras/` a la sección de discusión; complete el Anexo C (informe de validación).
