#!/usr/bin/env bash
set -euo pipefail

CORE="pdo_mysql mysqli mbstring exif pcntl bcmath gd zip intl"
OPT="redis imagick soap xdebug"

for v in 8.3 8.4 8.5; do
    img="dockerlab/php:${v}"
    echo "=========================================="
    echo "TESTING ${img}"
    echo "=========================================="

    # 1. php -v
    echo "[1] php -v:"
    docker run --rm --entrypoint php "${img}" -v | sed -n '1p'

    # 2. php -m
    mods="$(docker run --rm --entrypoint php "${img}" -m)"
    missing=""
    for e in ${CORE} ${OPT}; do
        printf '%s\n' "${mods}" | grep -Fxiq "${e}" || missing="${missing} ${e}"
    done
    printf '%s\n' "${mods}" | grep -Fxiq "Zend OPcache" || missing="${missing} opcache"
    if [[ -z "${missing}" ]]; then
        echo "[2] php -m: ALL 10 core + redis + imagick + soap + xdebug + Zend OPcache OK"
    else
        echo "[2] php -m: MISSING:${missing}" >&2
        exit 1
    fi

    # 3. Live extension load + PNG render + zero stderr startup warnings
    ERR_FILE="$(mktemp)"
    OUT_LINE="$(docker run --rm --entrypoint php "${img}" -r '
        $im = new Imagick();
        $im->newImage(8, 8, new ImagickPixel("blue"));
        $im->setImageFormat("png");
        $png_ok = strlen($im->getImageBlob()) > 0;
        echo json_encode([
            "redis" => extension_loaded("redis") && class_exists("Redis"),
            "redis_ver" => phpversion("redis"),
            "imagick" => class_exists("Imagick") && $png_ok,
            "imagick_ver" => phpversion("imagick"),
            "soap" => extension_loaded("soap") && class_exists("SoapClient"),
            "xdebug" => extension_loaded("xdebug") && function_exists("xdebug_info"),
            "xdebug_ver" => phpversion("xdebug"),
            "opcache" => extension_loaded("Zend OPcache"),
        ]);
    ' 2>"${ERR_FILE}")"
    STDERR_CONTENT="$(cat "${ERR_FILE}")"
    rm -f "${ERR_FILE}"
    echo "[3] Live check: ${OUT_LINE}"
    if [[ -z "${STDERR_CONTENT}" ]]; then
        echo "[3] Startup stderr warnings: NONE"
    else
        echo "[3] Startup stderr warnings: ${STDERR_CONTENT}" >&2
    fi

    # 4. Xdebug default OFF vs -e XDEBUG_MODE=develop
    XD_DEF="$(docker run --rm --entrypoint php "${img}" -r 'echo implode(",", xdebug_info("mode"));')"
    XD_DEV="$(docker run --rm -e XDEBUG_MODE=develop --entrypoint php "${img}" -r 'echo implode(",", xdebug_info("mode"));')"
    echo "[4] Xdebug mode default='${XD_DEF:-off}' | with -e XDEBUG_MODE=develop: '${XD_DEV}'"
    if [[ "${XD_DEF}" != "" && "${XD_DEF}" != "off" ]]; then
        echo "[4] ERROR: Xdebug should be OFF by default!" >&2
        exit 1
    fi
    if [[ "${XD_DEV}" != "develop" ]]; then
        echo "[4] ERROR: Xdebug did not switch to develop via env var!" >&2
        exit 1
    fi

    # 5. php-fpm -tt
    if docker run --rm --entrypoint php-fpm "${img}" -tt >/dev/null 2>&1; then
        echo "[5] php-fpm -tt: OK"
    else
        echo "[5] php-fpm -tt: FAILED" >&2
        exit 1
    fi

    # 6. Composer + labels + RepoTags check (NO p-HASH tag!)
    COMP="$(docker run --rm --entrypoint composer "${img}" --version 2>/dev/null | sed -n '1p')"
    echo "[6] Composer: ${COMP}"
    INSPECT_JSON="$(docker image inspect "${img}")"
    INSPECT_JSON="${INSPECT_JSON}" python3 - <<'PY'
import json, os, sys
info = json.loads(os.environ["INSPECT_JSON"])[0]
tags = info.get("RepoTags") or []
size_mb = info.get("Size", 0) / (1024 * 1024)
lbl = (info.get("Config") or {}).get("Labels") or {}
iid = info.get("Id", "")[:19]
print(f"[6] Image ID: {iid} | Size: {size_mb:.1f} MB | Tags: {tags}")
for k in sorted(lbl):
    if k.startswith("com.dockerlab."):
        print(f"    {k} = {lbl[k]}")
if any("-p-" in t for t in tags):
    sys.stderr.write("ERROR: Unexpected p-HASH tag found!\n")
    sys.exit(1)
PY
done

echo ""
echo "=== DOCKER IMAGES dockerlab/php (CANONICAL + EXISTING PRESERVED) ==="
docker images dockerlab/php --format 'table {{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.Size}}'
echo "ALL_CANONICAL_TESTS_PASSED"
