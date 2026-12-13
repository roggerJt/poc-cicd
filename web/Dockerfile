FROM node:24-alpine AS estilos
WORKDIR /web
RUN npm install --no-save --ignore-scripts --no-audit --no-fund tailwindcss@4.1.18 @tailwindcss/cli@4.1.18
COPY index.html app.js estilos.css ./
RUN node --check app.js && ./node_modules/.bin/tailwindcss -i estilos.css -o app.css --minify

FROM nginx:stable-alpine
RUN apk upgrade --no-cache
# El pipeline fija el SHA del commit; el color lo asigna el despliegue.
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION APP_COLOR=local
COPY nginx.conf /etc/nginx/nginx.conf
COPY --chmod=755 entrypoint.sh /usr/local/bin/web-entrypoint
COPY index.html app.js /srv/web/
COPY --from=estilos /web/app.css /srv/web/
USER nginx
EXPOSE 8080
HEALTHCHECK --interval=5s --timeout=3s --start-period=5s --retries=5 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
ENTRYPOINT ["/usr/local/bin/web-entrypoint"]
