# Entrada blue-green: dirige el tráfico al color activo y deja el otro como candidato de solo lectura.
# El color activo llega por el volumen /ruta (servicio conmutador); ACTIVO es el respaldo.
FROM nginx:stable-alpine
RUN apk upgrade --no-cache && mkdir /ruta && chown nginx:nginx /ruta
ARG ACTIVO=blue
ENV ACTIVO=$ACTIVO
COPY nginx.conf /etc/nginx/nginx.conf
COPY ruta.conf.tpl /etc/nginx/ruta.conf.tpl
COPY --chmod=755 entrypoint.sh /usr/local/bin/entrada
USER nginx
EXPOSE 8080
# Traefik solo enruta a contenedores sanos. La entrada ya no se recrea al conmutar, pero sí cuando
# cambia su imagen: durante el arranque se comprueba cada segundo para acortar esa ventana.
HEALTHCHECK --interval=5s --timeout=3s --start-period=15s --start-interval=1s --retries=5 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/_salud || exit 1
ENTRYPOINT ["/usr/local/bin/entrada"]
