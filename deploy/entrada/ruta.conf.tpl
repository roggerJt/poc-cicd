# activo @ACTIVO@
server {
    listen 8080;
    add_header X-Color-Activo @ACTIVO@ always;

    location = /_salud { access_log off; default_type text/plain; return 200 "ok\n"; }

    location = /_version {
        set $destino web-@ACTIVO@;
        proxy_pass http://$destino:8080;
    }

    # Verificación previa a la conmutación: solo lectura sobre el color inactivo.
    location /_candidato/ {
        limit_except GET { deny all; }
        set $candidato web-@CANDIDATO@;
        rewrite ^/_candidato(/.*)$ $1 break;
        proxy_pass http://$candidato:8080;
    }

    location / {
        limit_except GET HEAD { deny all; }
        set $destino web-@ACTIVO@;
        proxy_pass http://$destino:8080;
    }
}
