# syntax=docker/dockerfile:1

ARG PHP_VERSION=8.4
ARG COMPOSER_VERSION=2.11

FROM composer:${COMPOSER_VERSION} AS composer_bin

FROM php:${PHP_VERSION}-fpm-bookworm

ARG PHP_VERSION
ARG COMPOSER_VERSION
ARG PHP_EXTENSIONS=""
ARG MANIFEST_HASH=""
ARG SCHEMA_VERSION="2"

LABEL maintainer="DockerLab" \
      description="DockerLab canonical shared PHP ${PHP_VERSION} development runtime (FPM + CLI + Composer + Xdebug off by default)" \
      com.dockerlab.managed="true" \
      com.dockerlab.component="php" \
      com.dockerlab.role="canonical" \
      com.dockerlab.php.version="${PHP_VERSION}" \
      com.dockerlab.composer.version="${COMPOSER_VERSION}" \
      com.dockerlab.extensions="${PHP_EXTENSIONS}" \
      com.dockerlab.schema.version="${SCHEMA_VERSION}" \
      com.dockerlab.manifest.hash="${MANIFEST_HASH}"

ENV DEBIAN_FRONTEND=noninteractive \
    DOCKERLAB_PHP_VERSION="${PHP_VERSION}" \
    DOCKERLAB_ROLE="canonical" \
    COMPOSER_ALLOW_SUPERUSER=1 \
    XDEBUG_MODE=off

WORKDIR /var/www/html

# Step 1: Install core extensions conditionally (never fail on built-in modules
# such as Zend OPcache on PHP 8.5), purge only newly added -dev headers, keep
# all runtime libraries and $PHPIZE_DEPS intact.
RUN set -eux; \
    RUNTIME_PKGS="ca-certificates curl git unzip zip libfreetype6 libicu72 libjpeg62-turbo libonig5 libpng16-16 libwebp7 libzip4"; \
    BUILD_PKGS="libfreetype6-dev libicu-dev libjpeg62-turbo-dev libonig-dev libpng-dev libwebp-dev libzip-dev"; \
    apt-get update; \
    PRE_INSTALLED_BUILD=""; \
    for pkg in ${BUILD_PKGS}; do \
        if dpkg-query -W -f='${Status}' "${pkg}" 2>/dev/null | grep -q "install ok installed"; then \
            PRE_INSTALLED_BUILD="${PRE_INSTALLED_BUILD} ${pkg}"; \
        fi; \
    done; \
    apt-get install -y --no-install-recommends ${RUNTIME_PKGS} ${BUILD_PKGS}; \
    apt-mark manual ${RUNTIME_PKGS}; \
    TO_INSTALL=""; \
    for ext in pdo_mysql mysqli mbstring exif pcntl bcmath gd zip intl; do \
        if php -r "exit(extension_loaded('${ext}') ? 0 : 1);"; then \
            echo "[core] '${ext}' is already loaded (built-in); skipping install."; \
        else \
            TO_INSTALL="${TO_INSTALL} ${ext}"; \
        fi; \
    done; \
    case " ${TO_INSTALL} " in \
        *" gd "*) docker-php-ext-configure gd --with-freetype --with-jpeg --with-webp ;; \
    esac; \
    if [ -n "${TO_INSTALL}" ]; then \
        docker-php-ext-install -j1 ${TO_INSTALL}; \
    fi; \
    if php -m | grep -Fxiq 'Zend OPcache'; then \
        echo "[core] 'Zend OPcache' is already loaded (built-in); skipping install."; \
    else \
        docker-php-ext-install -j1 opcache; \
    fi; \
    TO_PURGE=""; \
    for pkg in ${BUILD_PKGS}; do \
        case " ${PRE_INSTALLED_BUILD} " in \
            *" ${pkg} "*) ;; \
            *) TO_PURGE="${TO_PURGE} ${pkg}" ;; \
        esac; \
    done; \
    if [ -n "${TO_PURGE}" ]; then \
        apt-get purge -y --auto-remove ${TO_PURGE}; \
    fi; \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

# Step 2: Copy Composer binary from pinned official Composer image
COPY --from=composer_bin /usr/bin/composer /usr/bin/composer

# Step 3: Copy managed PHP configuration defaults
COPY config/php.ini /usr/local/etc/php/conf.d/90-dockerlab-base.ini
COPY config/development.ini /etc/dockerlab/php/development.ini
COPY config/production.ini /etc/dockerlab/php/production.ini
COPY manifests/core.json /etc/dockerlab/php/core.json

# Step 4: Install ALL supported optional/development extensions from central manifest
# (redis, imagick, soap, xdebug) using existing modular installers + regression checks.
COPY manifests/extensions.json /tmp/dockerlab-build/manifests/extensions.json
COPY extensions/ /tmp/dockerlab-build/extensions/

RUN set -eux; \
    chmod +x /tmp/dockerlab-build/extensions/*.sh; \
    PHP_EXTENSIONS="${PHP_EXTENSIONS}" \
    EXTENSIONS_MANIFEST="/tmp/dockerlab-build/manifests/extensions.json" \
    EXTENSIONS_DIR="/tmp/dockerlab-build/extensions" \
    /tmp/dockerlab-build/extensions/install.sh; \
    cp /tmp/dockerlab-build/manifests/extensions.json /etc/dockerlab/php/extensions.json; \
    rm -rf /tmp/dockerlab-build /tmp/pear /var/lib/apt/lists/*

# Step 5: Verify core runtime + Composer + PHP-FPM during build
RUN set -eux; \
    for ext in pdo_mysql mysqli mbstring exif pcntl bcmath gd zip intl; do \
        php -r "exit(extension_loaded('${ext}') ? 0 : 1);"; \
    done; \
    php -r "exit(extension_loaded('Zend OPcache') ? 0 : 1);"; \
    composer --version; \
    php-fpm -tt

# Single image serves both PHP-FPM (default) and PHP-CLI (via --entrypoint php)
CMD ["php-fpm"]
