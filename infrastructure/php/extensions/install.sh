#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXTENSIONS_DIR="${EXTENSIONS_DIR:-${SCRIPT_DIR}}"
EXTENSIONS_MANIFEST="${EXTENSIONS_MANIFEST:-${SCRIPT_DIR}/../manifests/extensions.json}"
PHP_EXTENSIONS="${PHP_EXTENSIONS:-}"

# shellcheck source=/dev/null
source "${EXTENSIONS_DIR}/_helpers.sh"

if [[ -z "${PHP_EXTENSIONS//,/ }" || -z "$(printf '%s' "${PHP_EXTENSIONS}" | tr -d ', ')" ]]; then
    log_info "No optional PHP extensions requested."
    exit 0
fi

if [[ ! -f "${EXTENSIONS_MANIFEST}" ]]; then
    log_error "Extensions manifest not found: ${EXTENSIONS_MANIFEST}"
    exit 1
fi

PHP_MAJOR_MINOR="$(php -r 'echo PHP_MAJOR_VERSION . "." . PHP_MINOR_VERSION;')"
log_info "Detected PHP version: ${PHP_MAJOR_MINOR}"
log_info "Requested extensions: ${PHP_EXTENSIONS}"

# Validate, deduplicate, expand depends_on, sort, and emit TSV:
# name<TAB>version<TAB>installer<TAB>module<TAB>php_check
RESOLVED_LIST="$(
    php -r '
        $manifestPath = $argv[1];
        $phpVersion = $argv[2];
        $raw = $argv[3];

        $data = json_decode(file_get_contents($manifestPath), true);
        if (!is_array($data) || !isset($data["extensions"]) || !is_array($data["extensions"])) {
            fwrite(STDERR, "Invalid extensions manifest JSON\n");
            exit(1);
        }
        $registry = $data["extensions"];

        $requested = preg_split("/[,\s]+/", trim($raw), -1, PREG_SPLIT_NO_EMPTY);
        $resolved = [];
        $visiting = [];

        $visit = function (string $name) use (&$visit, &$resolved, &$visiting, $registry, $phpVersion): void {
            if (isset($resolved[$name])) {
                return;
            }
            if (isset($visiting[$name])) {
                fwrite(STDERR, "Circular extension dependency detected involving: {$name}\n");
                exit(1);
            }
            if (!isset($registry[$name])) {
                fwrite(STDERR, "Unsupported PHP extension: {$name}\n");
                exit(1);
            }
            $meta = $registry[$name];
            if (($meta["status"] ?? "") !== "supported") {
                fwrite(STDERR, "Extension is not supported (status=" . ($meta["status"] ?? "unknown") . "): {$name}\n");
                exit(1);
            }
            $supportedVersions = $meta["supported_php_versions"] ?? [];
            if (!in_array($phpVersion, $supportedVersions, true)) {
                fwrite(STDERR, "Extension {$name} does not support PHP {$phpVersion}\n");
                exit(1);
            }
            $visiting[$name] = true;
            foreach ($meta["depends_on"] ?? [] as $dep) {
                $visit($dep);
            }
            unset($visiting[$name]);
            $resolved[$name] = $meta;
        };

        foreach ($requested as $ext) {
            $visit(strtolower($ext));
        }

        // Preserve dependency order while sorting independent roots deterministically
        foreach ($resolved as $name => $meta) {
            $version = $meta["version"] ?? "";
            $installer = $meta["installer"] ?? "";
            $module = $meta["verification"]["module"] ?? $name;
            $check = str_replace(["\t", "\n"], " ", $meta["verification"]["php_check"] ?? "");
            echo implode("\t", [$name, $version, $installer, $module, $check]) . "\n";
        }
    ' "${EXTENSIONS_MANIFEST}" "${PHP_MAJOR_MINOR}" "${PHP_EXTENSIONS}"
)"

# Snapshot modules present before installing optional extensions so we can catch regressions.
BEFORE_MODULES_FILE="$(mktemp)"
AFTER_MODULES_FILE="$(mktemp)"
trap 'rm -f "${BEFORE_MODULES_FILE}" "${AFTER_MODULES_FILE}"' EXIT

php -m | grep -Ev '^(|\[.*\])$' | sort -u > "${BEFORE_MODULES_FILE}"

# Update PECL channel metadata once before installing PECL extensions.
if printf '%s\n' "${RESOLVED_LIST}" | cut -f1 | grep -Eqx 'redis|imagick|xdebug'; then
    pecl channel-update pecl.php.net || log_info "Warning: pecl channel-update failed; proceeding with cached channel metadata."
fi

while IFS=$'\t' read -r EXT_NAME EXT_VERSION EXT_INSTALLER EXT_MODULE EXT_CHECK; do
    [[ -z "${EXT_NAME}" ]] && continue
    INSTALLER_PATH="${EXTENSIONS_DIR}/${EXT_INSTALLER}"

    if [[ ! -f "${INSTALLER_PATH}" ]]; then
        log_error "Installer script missing for '${EXT_NAME}': ${INSTALLER_PATH}"
        exit 1
    fi

    if php -m | grep -Fxiq "${EXT_MODULE}"; then
        log_info "Extension '${EXT_NAME}' (module '${EXT_MODULE}') is already loaded; verifying..."
        verify_php_module "${EXT_MODULE}" "${EXT_CHECK}"
        continue
    fi

    log_info "=== Installing ${EXT_NAME} (version=${EXT_VERSION}, installer=${EXT_INSTALLER}) ==="
    EXT_NAME="${EXT_NAME}" \
    EXT_VERSION="${EXT_VERSION}" \
    EXT_MODULE="${EXT_MODULE}" \
    EXT_CHECK="${EXT_CHECK}" \
    PHP_MAJOR_MINOR="${PHP_MAJOR_MINOR}" \
    EXTENSIONS_DIR="${EXTENSIONS_DIR}" \
    bash "${INSTALLER_PATH}"

    verify_php_module "${EXT_MODULE}" "${EXT_CHECK}"
done <<< "${RESOLVED_LIST}"

# Regression check: ensure no previously loaded module disappeared or broke.
php -m | grep -Ev '^(|\[.*\])$' | sort -u > "${AFTER_MODULES_FILE}"
MISSING_MODULES="$(comm -23 "${BEFORE_MODULES_FILE}" "${AFTER_MODULES_FILE}" || true)"
if [[ -n "${MISSING_MODULES}" ]]; then
    log_error "Regression detected! The following previously loaded modules disappeared:"
    printf '%s\n' "${MISSING_MODULES}" >&2
    exit 1
fi

# Verify PHP-FPM configuration still parses cleanly.
log_info "Testing PHP-FPM configuration..."
php-fpm -tt

# Clean apt caches and pear temp files.
rm -rf /var/lib/apt/lists/* /tmp/pear

log_info "All requested extensions installed and verified successfully."
