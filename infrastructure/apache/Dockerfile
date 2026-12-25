# syntax=docker/dockerfile:1

ARG APACHE_BASE_IMAGE=httpd:2.4.72-alpine

FROM ${APACHE_BASE_IMAGE}

ARG APACHE_VERSION="2.4.72"
ARG MANIFEST_HASH=""
ARG SCHEMA_VERSION="1"

LABEL maintainer="DockerLab" \
      description="DockerLab independent reusable Apache 2.4 web server & FastCGI proxy (NO PHP included)" \
      com.dockerlab.managed="true" \
      com.dockerlab.component="apache" \
      com.dockerlab.version="stable" \
      com.dockerlab.apache.version="${APACHE_VERSION}" \
      com.dockerlab.schema.version="${SCHEMA_VERSION}" \
      com.dockerlab.manifest.hash="${MANIFEST_HASH}"

# Copy modular DockerLab Apache configuration, minimal modules, snippets, templates, and default health vhost.
# NO PHP binary or mod_php is installed in this image.
COPY config/httpd.conf /usr/local/apache2/conf/httpd.conf
COPY modules/ /usr/local/apache2/conf/dockerlab/modules/
COPY config/ports.conf config/mpm.conf config/logging.conf config/security.conf config/headers.conf config/compression.conf config/ssl.conf /usr/local/apache2/conf/dockerlab/config/
COPY snippets/ /usr/local/apache2/conf/dockerlab/snippets/
COPY templates/ /usr/local/apache2/conf/dockerlab/templates/
COPY conf.d/ /usr/local/apache2/conf/dockerlab/conf.d/

# Create runtime dirs, static /healthz file, and validate config at build time.
RUN set -eux; \
    mkdir -p /usr/local/apache2/conf/dockerlab/sites /usr/local/apache2/ssl /usr/local/apache2/logs /var/www/html; \
    printf 'ok\n' > /usr/local/apache2/htdocs/healthz; \
    chown -R www-data:www-data /usr/local/apache2/logs; \
    httpd -t

STOPSIGNAL SIGWINCH

EXPOSE 80 443

# Lightweight healthcheck using BusyBox/Alpine wget (already present in base image)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1 || exit 1

CMD ["httpd-foreground"]
