# syntax=docker/dockerfile:1

ARG PHP_VERSION=8.4
ARG COMPOSER_VERSION=2.11

FROM composer:${COMPOSER_VERSION} AS composer_bin

FROM php:${PHP_VERSION}-fpm-bookworm

ARG PHP_VERSION
ARG COMPOSER_VERSION
ARG BASE_MANIFEST_HASH=""
ARG SCHEMA_VERSION="1"

LABEL maintainer="DockerLab" \
      description="DockerLab reusable PHP ${PHP_VERSION} base runtime (FPM + CLI)" \
      org.dockerlab.managed="true" \
      org.dockerlab.component="php" \
      org.dockerlab.role="base" \
      org.dockerlab.php.version="${PHP_VERSION}" \
      org.dockerlab.composer.version="${COMPOSER_VERSION}" \
      org.dockerlab.schema.version="${SCHEMA_VERSION}" \
      org.dockerlab.manifest.hash="${BASE_MANIFEST_HASH}" \
      org.dockerlab.extensions="" \
      org.dockerlab.extensions.hash="none"

ENV DEBIAN_FRONTEND=noninteractive \
    DOCKERLAB_PHP_VERSION="${PHP_VERSION}" \
    DOCKERLAB_ROLE="base" \
    COMPOSER_ALLOW_SUPERUSER=1

WORKDIR /var/www/html

# Install runtime utilities/libraries and temporary build headers, compile core
# extensions single-threaded (-j1) for stability, then purge build-only headers.
# NOTE: Base $PHPIZE_DEPS (gcc, make, autoconf, etc.) from the official PHP image
# are intentionally preserved so profile images can compile optional extensions.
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
    docker-php-ext-configure gd --with-freetype --with-jpeg --with-webp; \
    docker-php-ext-install -j1 \
        pdo_mysql \
        mysqli \
        mbstring \
        exif \
        pcntl \
        bcmath \
        gd \
        zip \
        intl; \
    if ! php -m | grep -qi '^Zend OPcache$'; then \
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

# Copy Composer binary from pinned official Composer image
COPY --from=composer_bin /usr/bin/composer /usr/bin/composer

# Copy managed PHP configurations:
# - php.ini is active by default (safe defaults)
# - development.ini & production.ini are stored in /etc/dockerlab/php for easy mounting/reference
COPY config/php.ini /usr/local/etc/php/conf.d/90-dockerlab-base.ini
COPY config/development.ini /etc/dockerlab/php/development.ini
COPY config/production.ini /etc/dockerlab/php/production.ini
COPY manifests/core.json /etc/dockerlab/php/core.json

# Verify base runtime integrity during build
RUN set -eux; \
    for ext in pdo_mysql mysqli mbstring exif pcntl bcmath gd zip intl; do \
        php -r "exit(extension_loaded('${ext}') ? 0 : 1);"; \
    done; \
    php -r "exit(extension_loaded('Zend OPcache') ? 0 : 1);"; \
    composer --version; \
    php-fpm -tt

# Single image serves both PHP-FPM (default) and PHP-CLI (via --entrypoint php)
CMD ["php-fpm"]
