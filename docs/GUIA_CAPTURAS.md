# Guía de capturas para completar el informe

Ya están documentados el registro de un pedido, la consulta móvil, las dos API, el rechazo de duplicados, la caída y recuperación de Clientes, el ensayo de cambio de ruta y los tableros locales. No hace falta repetirlos. Esta guía distingue las pantallas disponibles de las que requieren una nueva ejecución.

## 1. Cómo tomar y entregar cada captura

1. En Windows, abra la pantalla que se indica y pulse `Win + Mayús + S`. Seleccione **Rectángulo** y encuadre el nombre de la aplicación, el resultado y, si aparece, la fecha o el identificador de ejecución. Use dos capturas si el texto no se lee al tamaño normal.
2. Abra la notificación de Recortes. Recorte o cubra con un rectángulo opaco los datos privados. Guarde una copia en PNG y vuelva a abrirla para comprobar la ocultación. No tape el estado, el nombre del trabajo ni el SHA corto del código.
3. Oculte la dirección IP, los datos de pago, los identificadores de cuenta, la barra de direcciones del panel, nombres de usuario del servidor, otros proyectos y correos personales. No capture archivos de entorno, secretos, llaves, cookies, cabeceras de autorización, códigos QR ni enlaces de acceso temporal.
4. Adjunte al chat las copias protegidas. Indique fecha, hora, zona horaria y entorno de cada grupo. Por ejemplo: «E03a y E03b, GitHub Actions, ejecución 49018004526». No envíe credenciales. Las imágenes de configuración interna no forman parte de la entrega académica.

## 2. Pantallas que se pueden consultar ahora

### Control de gasto de GitHub (solo para decidir si se puede abrir el PR)

1. Entre en GitHub con la cuenta propietaria. Pulse la foto de perfil, **Settings** y **Billing and licensing**. En la vista de uso, seleccione **Actions** y el mes actual.
2. Busque los minutos incluidos, consumidos y disponibles. En **Budgets and alerts**, revise si el presupuesto de Actions cubre esta cuenta o este repositorio y si está activado **Stop usage when budget limit is reached**. Una alerta por sí sola no bloquea el gasto.
3. No cambie el presupuesto ni agregue un medio de pago para obtener la captura. Puede informar el saldo y el límite por escrito en vez de enviar la pantalla. Si no aparece el dato, indíquelo. Esta comprobación no sustituye la factura del servidor.

### E11. Servidor

1. Abra el panel de Dokploy que usa habitualmente. Si el destino figura en **Servers**, selecciónelo. Si es el servidor donde está instalado el propio panel y no aparece en esa lista, abra el panel de su proveedor y entre a la ficha de la instancia.
2. Encuadre el nombre no sensible de la instancia, el estado, la región, el tamaño y el sistema operativo. Si faltan campos, use una segunda captura de la ficha técnica del proveedor. Guarde `E11-servidor.png`. No abra la sección de credenciales.
3. Si no puede identificar la instancia destinada al proyecto, espere. No cree una máquina ni un servicio para obtener la imagen. El anexo C describe Azure. Si el proveedor real es otro, identifíquelo por su nombre para documentar el cambio en E11 y E18. No rotule la captura como Azure.

### E18. Costos y presupuesto

1. En el panel del proveedor del servidor, abra facturación o consumo, seleccione la instancia y el periodo evaluado. Mantenga visibles periodo, moneda y costo real. Guarde `E18a-consumo.png`.
2. Si existe un presupuesto, abra la vista de presupuestos o alertas y guarde `E18b-presupuesto.png` con el importe, el periodo y los umbrales de aviso, sin destinatarios. Si el servidor es compartido, aclare si se ve el costo de toda la instancia o solo el del proyecto. No use una cotización en lugar del consumo real. Si no hay presupuesto, indíquelo sin crear uno.

### E3 y E4. Controles que sí terminaron en la ejecución anterior

1. Abra [la ejecución 49018004526](https://github.com/roggerJt/poc-cicd/actions/runs/49018004526). La ejecución global falló. No se usa como evidencia de despliegue exitoso.
2. Entre en [Calidad de Clientes](https://github.com/roggerJt/poc-cicd/actions/runs/49018004526/job/150772636007). Expanda **Pruebas unitarias y de contrato con cobertura**. Capture la cantidad de pruebas y `Total coverage` en `E03a-clientes.png`.
3. En el mismo trabajo expanda **SAST (bandit)** y **Análisis de dependencias (pip-audit)**. Capture el resultado de ambos en `E04a-clientes.png`. Si no caben, use dos imágenes.
4. Repita los pasos 2 y 3 en [Calidad de Pedidos](https://github.com/roggerJt/poc-cicd/actions/runs/49018004526/job/150772636192). Use `E03b-pedidos.png` y `E04b-pedidos.png`. Ya hay extractos de texto; las pantallas complementan esos registros.

## 3. Cuando la rama y el nuevo flujo estén en GitHub

No pulse **Re-run jobs**, **Run workflow**, **Merge** ni **Approve** para tomar estas capturas. El código de la rama debe estar publicado para E1. En una solicitud de integración (PR) se pueden recoger E3, E4, E5 y E7. Para V1, conserve E2 a E8 de la misma ejecución de `main`, sin mezclar registros históricos.

La publicación en GHCR solo se ejecuta con un `push` a `main`. El despliegue también exige que hayan pasado las tres construcciones, que `DEPLOY_ENABLED` sea `true` y que el entorno `produccion` tenga acceso SSH al destino autorizado. Si **Despliegue blue-green** dice **Skipped**, anote el identificador y deténgase para E2, E8 y las capturas de esa entrega en el servidor. No cambie variables ni abra los secretos.

1. **E1.** Abra [el repositorio privado](https://github.com/roggerJt/poc-cicd), pestaña **Code**. Seleccione `integracion/web-sin-kong` cuando aparezca. Muestre el nombre de la rama, el commit y las carpetas `services`, `web`, `deploy`, `tests` y `.github`. Guarde `E01-repositorio.png`. No abra archivos de entorno ni la pestaña de diferencias del archivo retirado.
2. **E2.** En **Actions → ci-cd** abra la ejecución y seleccione **Summary**. Capture evento, fecha, SHA, duración y grafo. Guarde `E02-grafo.png` solo cuando haya terminado correctamente, incluido el despliegue. Si la ejecución corresponde al PR, guárdela como `CI-pr.png`: el despliegue omitido es normal en un PR.
3. **E3 y E4.** En el menú izquierdo de la nueva ejecución abra **Calidad y seguridad (clientes)** y **Calidad y seguridad (pedidos)**. Repita los pasos de la sección 2. Conserve los dos juegos en carpetas distintas, una por ejecución. Si están disponibles, descargue también **Summary → Artifacts → reportes-clientes** y **reportes-pedidos**. Conserve el `coverage.xml` de cada servicio por separado: la cobertura de líneas y la combinada con ramas son medidas distintas.
4. **E5.** Abra cada trabajo **Construcción y escaneo de imagen**. Expanda **Escaneo de vulnerabilidades de la imagen (Trivy)**. Muestre imagen, etiqueta y resumen. Guarde `E05-clientes.png`, `E05-pedidos.png` y `E05-web.png`.
5. **E6.** Tras una publicación real desde `main`, abra **Packages** desde el repositorio o el perfil propietario. Entre en cada paquete y capture el nombre y la etiqueta de versión que coincide con el SHA. Use `E06-clientes.png`, `E06-pedidos.png` y `E06-web.png`.
6. **E7.** En **Integración extremo a extremo y DAST**, abra **Probar la web y la comunicación entre servicios** y capture `INTEGRACION OK` en `E07a-integracion.png`. Es el mensaje actual, en lugar del antiguo `SMOKE OK`. En **Summary → Artifacts**, descargue `integracion-logs` de la ejecución de confianza y descomprímalo. Si se generó `report_html.html`, capture el resumen de alertas en `E07b-zap.png`. La ausencia del informe no significa cero alertas.
7. **E8.** En **Despliegue blue-green**, expanda **Enviar solo los archivos de despliegue y activar la versión**. Encuadre las líneas `Preparando` y `Versión activa`, con color y SHA. Guarde `E08-despliegue.png`. Capture aparte el entorno y la aprobación si se solicitó. No muestre el paso de configuración SSH.

### V2 y V3. Controles en un ensayo aislado y autorizado

1. **E9.** Abra **Pull requests → solicitud del ensayo → Checks**. Abra el trabajo de calidad que falló y expanda la prueba. Guarde el nombre de la prueba y el resultado en `E09a-prueba.png`. Vuelva al resumen de esa ejecución en **Actions** y capture el trabajo fallido y los dependientes omitidos en `E09b-bloqueo.png`. Un error de configuración no demuestra el bloqueo por una prueba.
2. **E10.** Antes del ensayo de reversión, consulte `/_version` como se indica en la sección 4 y guarde `E10a-antes.png`. Debe existir una versión operativa anterior. No provoque fallos ni fusione cambios para obtener la imagen.
3. En la ejecución del ensayo, abra el mismo paso de E8. Capture el SHA candidato, el error y, si aparece, `Fallo de conmutación: restaurando la ruta anterior` en `E10b-fallo.png`. Repita la consulta de versión al terminar y guarde `E10c-despues.png`. Conserve las horas de inicio y recuperación en UTC. Compruebe que el color y el SHA coinciden con la versión inicial. Una línea que anuncia la restauración no acredita por sí sola que el servicio se recuperó.
4. El flujo revisado no genera `deploy/state/despliegues.csv` ni archivos `.active`. Para E10 y E13 conserve los registros de Actions y las consultas de versión. Esta diferencia con el anexo C debe quedar explícita. El ensayo local con imágenes idénticas no acredita V3.

## 4. Cuando exista un despliegue remoto verificado

1. **E12 y E13.** Use una terminal ya autorizada del servidor de la prueba. Ejecute la primera línea y guarde `E12-contenedores.png` con los nombres y el estado. Ejecute las otras dos líneas y guarde `E13-version.png` con la hora UTC, el color y el SHA. Indique a qué ejecución corresponde. Si la consulta falla o no aparece la versión, informe el error. No utilice el puerto 8100 del laboratorio local.

   ```bash
   docker ps --filter label=com.docker.compose.project=poc-cicd-release --format 'table {{.Names}}\t{{.Status}}'
   date -u +%FT%TZ
   curl -fsS --max-time 5 http://127.0.0.1:18180/_version && echo
   ```

2. **Dominio, material complementario.** El despliegue por SSH no crea un servicio en el panel. Solo si ya se configuró una entrada en Dokploy, abra **Projects → proyecto de la prueba → servicio de entrada → Domains** y capture su estado en `D01-dominio.png`. Oculte la IP, incluso dentro del nombre. Para `D02-web.png` espere a tener una dirección HTTPS verificada y acceso restringido. Abra una ventana privada, acceda por el mecanismo autorizado y capture solo la aplicación con datos ficticios. Si solo hay HTTP, el navegador advierte sobre el certificado o no hay control de acceso, no continúe. No publique el puerto `18180` ni utilice `sslip.io` por HTTP para enviar credenciales.
3. **E14 y E15.** El despliegue actual no instala monitoreo remoto. Si no existe, indique «sin monitoreo remoto» y omita ambas capturas. Si ya existe, abra el tablero de Grafana de ese servidor, seleccione el intervalo de la conmutación y muestre tráfico antes y después con la leyenda por versión o color. Guarde `E14-grafana.png`. En Prometheus del mismo entorno, abra **Status → Target health** y capture los objetivos y el estado en `E15-prometheus.png`. No exponga los paneles a Internet ni sustituya estas imágenes por las locales.
4. **E16.** En el repositorio, abra **Deployments** desde la página principal y filtre por `produccion` si está disponible. Capture fecha, estado y commit de las entregas en `E16-historial.png`. La configuración del entorno no sustituye el historial.
5. **E17.** Tras las mediciones, abra `data/mediciones_manual.csv` en modo de lectura. Para `E17-manual.png`, muestre encabezados, fechas, duración y resultado. Adjunte también el CSV revisado, sin anotaciones privadas. En el corte de este informe los tres CSV solo contienen encabezados.

## 5. Qué entregar para las demás pruebas del anexo C

- **V4 y V5.** No las repita. Ya se conservan los registros del límite por IP y las dos series de interrupción de Clientes. La prueba por IP no acredita una cuota por clave. En V5, una captura de la interfaz no mide el tiempo de respuesta: se conservan los tiempos y los estados HTTP de cada intento.
- **V6 y V7.** Solo después de medir en el mismo destino al menos diez despliegues manuales y diez automatizados comparables, adjunte `data/mediciones_manual.csv`, `data/mediciones_pipeline.csv` y el registro de incidentes `data/incidentes.csv` revisados. Conserve los identificadores de las ejecuciones de E16 y los informes de cobertura. Los intentos bloqueados antes de desplegar no completan la muestra. El procedimiento figura en la sección 5 de la [guía de implementación](GUIA_IMPLEMENTACION.md). No genere despliegues solo para tomar capturas.

Fuentes de consulta: [presupuestos de GitHub](https://docs.github.com/en/billing/how-tos/set-up-budgets), [dominios generados por Dokploy](https://docs.dokploy.com/docs/core/domains/generated) y [guía de implementación](GUIA_IMPLEMENTACION.md). Los nombres de los menús pueden variar con el idioma, el plan y la versión del panel.
