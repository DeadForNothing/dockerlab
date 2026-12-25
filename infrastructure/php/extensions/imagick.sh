#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${EXTENSIONS_DIR:-${SCRIPT_DIR}}/_helpers.sh"

EXT_VERSION="${EXT_VERSION:-3.8.1}"
RUNTIME_DEPS=(
    libmagickwand-6.q16-6
    libmagickcore-6.q16-6
    libmagickcore-6.q16-6-extra
    imagemagick-6-common
)
BUILD_DEPS=(
    libmagickwand-dev
)

log_info "Installing Imagick ${EXT_VERSION} for PHP ${PHP_MAJOR_MINOR:-unknown}..."

apt_update_once
apt_install_runtime "${RUNTIME_DEPS[@]}"
ADDED_BUILD_DEPS="$(apt_install_build_track "${BUILD_DEPS[@]}")"

cleanup_build_deps() {
    apt_purge_build "${ADDED_BUILD_DEPS:-}"
}
trap cleanup_build_deps EXIT

pecl_install_with_retry "imagick-${EXT_VERSION}" 3
docker-php-ext-enable imagick

# Verify library linkage and Imagick class before cleanup
php -r '
    $im = new Imagick();
    $ver = Imagick::getVersion();
    $formats = $im->queryFormats();
    if (empty($ver["versionString"]) || count($formats) === 0) {
        fwrite(STDERR, "Imagick failed functional check\n");
        exit(1);
    }
    fwrite(STDERR, "[ext] Imagick version: " . $ver["versionString"] . " (" . count($formats) . " formats)\n");
'

cleanup_build_deps
trap - EXIT

# Re-verify actual rendering after purging build-only dependencies
php -r '
    $im = new Imagick();
    $im->newImage(10, 10, new ImagickPixel("white"));
    $im->setImageFormat("png");
    $blob = $im->getImageBlob();
    if (strlen($blob) === 0) {
        fwrite(STDERR, "Imagick PNG render failed after purging build deps\n");
        exit(1);
    }
'

log_info "Imagick ${EXT_VERSION} installed and verified after cleanup."
