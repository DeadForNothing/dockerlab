# syntax=docker/dockerfile:1

ARG NGINX_BASE_IMAGE=nginx:1.30.9-alpine

FROM ${NGINX_BASE_IMAGE}

ARG NGINX_VERSION="1.30.9"
ARG MANIFEST_HASH=""
ARG SCHEMA_VERSION="1"

LABEL maintainer="DockerLab" \
      description="DockerLab independent reusable Nginx reverse proxy & web server (NO PHP included)" \
      com.dockerlab.managed="true" \
      com.dockerlab.component="nginx" \
      com.dockerlab.version="stable" \
      com.dockerlab.nginx.version="${NGINX_VERSION}" \
      com.dockerlab.schema.version="${SCHEMA_VERSION}" \
      com.dockerlab.manifest.hash="${MANIFEST_HASH}"

# Copy modular DockerLab Nginx configuration, snippets, templates, and default health vhost.
# No PHP binary or PHP-FPM runtime is installed in this image.
COPY config/nginx.conf /etc/nginx/nginx.conf
COPY config/mime.types /etc/nginx/mime.types
COPY config/security.conf /etc/nginx/dockerlab/config/security.conf
COPY config/gzip.conf /etc/nginx/dockerlab/config/gzip.conf
COPY config/fastcgi.conf /etc/nginx/dockerlab/config/fastcgi.conf
COPY config/proxy.conf /etc/nginx/dockerlab/config/proxy.conf
COPY snippets/ /etc/nginx/dockerlab/snippets/
COPY templates/ /etc/nginx/dockerlab/templates/
COPY conf.d/ /etc/nginx/conf.d/

# Ensure runtime directories exist for mounted virtual hosts, local SSL certs, and logs.
RUN set -eux; \
    rm -f /etc/nginx/conf.d/default.conf; \
    mkdir -p /etc/nginx/sites /etc/nginx/ssl /var/log/nginx /var/www/html; \
    chown -R nginx:nginx /var/log/nginx; \
    nginx -t

STOPSIGNAL SIGQUIT

EXPOSE 80 443

# Lightweight healthcheck using BusyBox/Alpine wget (already present in base image)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1 || exit 1

CMD ["nginx", "-g", "daemon off;"]
