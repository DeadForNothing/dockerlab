# syntax=docker/dockerfile:1

ARG BASE_IMAGE=dockerlab/php:8.4-base

FROM ${BASE_IMAGE}

ARG PHP_VERSION
ARG PHP_EXTENSIONS=""
ARG PROFILE_HASH=""
ARG BASE_MANIFEST_HASH=""
ARG MANIFEST_VERSION="1"
ARG PROFILE_NAME=""
ARG SCHEMA_VERSION="1"

LABEL maintainer="DockerLab" \
      description="DockerLab PHP ${PHP_VERSION} profile runtime (${PHP_EXTENSIONS})" \
      org.dockerlab.managed="true" \
      org.dockerlab.component="php" \
      org.dockerlab.role="profile" \
      org.dockerlab.php.version="${PHP_VERSION}" \
      org.dockerlab.schema.version="${SCHEMA_VERSION}" \
      org.dockerlab.manifest.version="${MANIFEST_VERSION}" \
      org.dockerlab.base.hash="${BASE_MANIFEST_HASH}" \
      org.dockerlab.profile.hash="${PROFILE_HASH}" \
      org.dockerlab.profile.name="${PROFILE_NAME}" \
      org.dockerlab.extensions="${PHP_EXTENSIONS}"

ENV DOCKERLAB_ROLE="profile" \
    DOCKERLAB_EXTENSIONS="${PHP_EXTENSIONS}" \
    DOCKERLAB_PROFILE_HASH="${PROFILE_HASH}"

# Copy extension registry and modular installers into a temporary build dir,
# execute installation + full regression verification, then remove build scripts.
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

# Keep default CMD from base image (php-fpm); CLI works via --entrypoint php
CMD ["php-fpm"]
