#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

require_runtime

IMAGE_NAME="$(manifest_field image.full_name)"
PASS=0
FAIL=0
RUN_ID="$$"
PREFIX="dlab-apache-test-${RUN_ID}"

TMP_DIR="$(mktemp -d)"
NET_A="${PREFIX}-net-a"
NET_B="${PREFIX}-net-b"
NET_C="${PREFIX}-net-c"
CREATED_CONTAINERS=()
CREATED_NETWORKS=()

cleanup() {
    local c n
    for c in "${CREATED_CONTAINERS[@]}"; do
        docker rm -f "${c}" >/dev/null 2>&1 || true
    done
    for n in "${CREATED_NETWORKS[@]}"; do
        docker network rm "${n}" >/dev/null 2>&1 || true
    done
    rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

pass() {
    printf '[PASS] %s\n' "$*"
    PASS=$((PASS + 1))
}

fail() {
    printf '[FAIL] %s\n' "$*" >&2
    FAIL=$((FAIL + 1))
}

assert_eq() {
    local desc="$1" actual="$2" expected="$3"
    if [[ "${actual}" == "${expected}" ]]; then
        pass "${desc}: ${actual}"
    else
        fail "${desc}: expected='${expected}' actual='${actual}'"
    fi
}

# Fetch via HTTP inside a helper container (Apache alpine ships wget, not curl)
http_get_body() {
    local cname="$1" host="$2" path="${3:-/}"
    docker exec "${cname}" wget -qO- --header="Host: ${host}" "http://127.0.0.1${path}" 2>/dev/null || true
}

http_get_code() {
    local cname="$1" host="$2" path="${3:-/}"
    docker exec "${cname}" sh -c "wget -S --spider --header='Host: ${host}' 'http://127.0.0.1${path}' 2>&1 | awk '/^  HTTP\//{c=\$2} END{print c}'" 2>/dev/null || true
}

http_get_headers() {
    local cname="$1" host="$2" path="${3:-/}"
    docker exec "${cname}" sh -c "wget -S --spider --header='Host: ${host}' 'http://127.0.0.1${path}' 2>&1" 2>/dev/null || true
}

wait_for_health() {
    local cname="$1"
    local attempts=25
    while [[ "${attempts}" -gt 0 ]]; do
        if docker exec "${cname}" wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1; then
            return 0
        fi
        sleep 0.5
        attempts=$((attempts - 1))
    done
    return 1
}

render_template() {
    local tpl="$1" out="$2"
    shift 2
    python3 - "${tpl}" "${out}" "$@" <<'PY'
import sys
with open(sys.argv[1], "r", encoding="utf-8") as f:
    text = f.read()
for pair in sys.argv[3:]:
    k, v = pair.split("=", 1)
    text = text.replace("${" + k + "}", v)
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write(text)
PY
}

if ! docker_image_exists "${IMAGE_NAME}"; then
    log_error "Image ${IMAGE_NAME} not found. Run ./scripts/build.sh first."
    exit 1
fi

echo "=== Test 1-4: Build, Reuse, No-PHP, and httpd -t ==="
REUSE_OUT="$("${SCRIPT_DIR}/build.sh" 2>&1)"
printf '%s\n' "${REUSE_OUT}" | grep -q "Status: reused" \
    && pass "Image reused without unnecessary rebuild" \
    || fail "Expected Status: reused from build.sh"

APACHE_VER="$(docker run --rm --entrypoint httpd "${IMAGE_NAME}" -v | sed -n '1p')"
pass "Apache image present: ${APACHE_VER}"

if docker run --rm --entrypoint sh "${IMAGE_NAME}" -c 'command -v php >/dev/null 2>&1'; then
    fail "PHP binary MUST NOT exist inside Apache image"
else
    pass "Confirmed zero PHP binary inside Apache image"
fi

if docker run --rm --entrypoint httpd "${IMAGE_NAME}" -M | grep -qi 'php'; then
    fail "mod_php MUST NOT be loaded in Apache"
else
    pass "Confirmed zero mod_php module loaded"
fi

docker run --rm --entrypoint httpd "${IMAGE_NAME}" -t >/dev/null 2>&1 \
    && pass "Base httpd -t succeeded" \
    || fail "Base httpd -t failed"

# Prepare isolated test sites
mkdir -p "${TMP_DIR}/sites" "${TMP_DIR}/static/uploads" "${TMP_DIR}/site-a/uploads" "${TMP_DIR}/site-a/storage/app/public" "${TMP_DIR}/site-a/.git" "${TMP_DIR}/site-b" "${TMP_DIR}/site-c"

printf '<h1>DockerLab Apache Static OK</h1>\n' > "${TMP_DIR}/static/index.html"
printf 'SECRET=no\n' > "${TMP_DIR}/static/.env"
printf '<?php echo "bad";' > "${TMP_DIR}/static/uploads/shell.php"

for s in site-a site-b site-c; do
    cat > "${TMP_DIR}/${s}/index.php" <<PHP
<?php
header('Content-Type: text/plain');
echo "SITE=${s}|PHP=" . PHP_VERSION . "|PATH_INFO=" . (\$_SERVER['PATH_INFO'] ?? 'NONE') . "|HTTPS=" . (\$_SERVER['HTTPS'] ?? 'off');
PHP
done

printf 'SECRET=top\n' > "${TMP_DIR}/site-a/.env"
printf 'git\n' > "${TMP_DIR}/site-a/.git/config"
printf '{}\n' > "${TMP_DIR}/site-a/composer.json"
printf '{}\n' > "${TMP_DIR}/site-a/composer.lock"
printf '<?php echo 1;' > "${TMP_DIR}/site-a/wp-config.php"
printf '<?php echo "evil";' > "${TMP_DIR}/site-a/uploads/evil.php"
printf '<?php echo "evil";' > "${TMP_DIR}/site-a/storage/app/public/evil.php"
printf 'RewriteEngine On\n' > "${TMP_DIR}/site-a/.htaccess"

render_template "${DOCKERLAB_APACHE_ROOT}/templates/static-site.conf.template" "${TMP_DIR}/sites/static.conf" \
    "SERVER_NAME=static.local" \
    "SITE_SLUG=static" \
    "DOCUMENT_ROOT=/var/www/static"

render_template "${DOCKERLAB_APACHE_ROOT}/templates/php-site.conf.template" "${TMP_DIR}/sites/site-a.conf" \
    "SERVER_NAME=site-a.local" \
    "SITE_SLUG=site-a" \
    "DOCUMENT_ROOT=/var/www/site-a" \
    "PHP_FPM_HOST=${PREFIX}-php83" \
    "PHP_FPM_PORT=9000" \
    "CLIENT_MAX_BODY=67108864"

render_template "${DOCKERLAB_APACHE_ROOT}/templates/php-site.conf.template" "${TMP_DIR}/sites/site-b.conf" \
    "SERVER_NAME=site-b.local" \
    "SITE_SLUG=site-b" \
    "DOCUMENT_ROOT=/var/www/site-b" \
    "PHP_FPM_HOST=${PREFIX}-php85" \
    "PHP_FPM_PORT=9000" \
    "CLIENT_MAX_BODY=67108864"

render_template "${DOCKERLAB_APACHE_ROOT}/templates/php-site.conf.template" "${TMP_DIR}/sites/site-c.conf" \
    "SERVER_NAME=site-c.local" \
    "SITE_SLUG=site-c" \
    "DOCUMENT_ROOT=/var/www/site-c" \
    "PHP_FPM_HOST=${PREFIX}-php84" \
    "PHP_FPM_PORT=9000" \
    "CLIENT_MAX_BODY=67108864"

render_template "${DOCKERLAB_APACHE_ROOT}/templates/reverse-proxy.conf.template" "${TMP_DIR}/sites/proxy.conf" \
    "SERVER_NAME=proxy.local" \
    "SITE_SLUG=proxy" \
    "UPSTREAM_HOST=${PREFIX}-backend" \
    "UPSTREAM_PORT=8000" \
    "CLIENT_MAX_BODY=16777216"

# Create 3 isolated project networks
for n in "${NET_A}" "${NET_B}" "${NET_C}"; do
    docker network create --label com.dockerlab.test=true "${n}" >/dev/null
    CREATED_NETWORKS+=("${n}")
done

# Start PHP-FPM 8.3 (NET_A), 8.5 (NET_B), 8.4 (NET_C) + reverse proxy backend (NET_C)
docker run -d --name "${PREFIX}-php83" --network "${NET_A}" -v "${TMP_DIR}/site-a:/var/www/site-a:ro" dockerlab/php:8.3-base >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-php83")
docker run -d --name "${PREFIX}-php85" --network "${NET_B}" -v "${TMP_DIR}/site-b:/var/www/site-b:ro" dockerlab/php:8.5-base >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-php85")
docker run -d --name "${PREFIX}-php84" --network "${NET_C}" -v "${TMP_DIR}/site-c:/var/www/site-c:ro" dockerlab/php:8.4-full >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-php84")

cat > "${TMP_DIR}/backend.php" <<'PHP'
<?php
header('Content-Type: text/plain');
echo "APACHE_PROXY_OK|host=" . ($_SERVER['HTTP_HOST'] ?? '') . "|xfp=" . ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '');
PHP
docker run -d --name "${PREFIX}-backend" --network "${NET_C}" \
    -v "${TMP_DIR}/backend.php:/backend.php:ro" \
    --entrypoint php dockerlab/php:8.4-base -S 0.0.0.0:8000 /backend.php >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-backend")

# Start Apache bound to 127.0.0.1:8082 (for coexistence test with Nginx on 8088!)
docker run -d --name "${PREFIX}-apache" --network "${NET_C}" \
    -p 127.0.0.1:8082:80 \
    -v "${TMP_DIR}/sites:/usr/local/apache2/conf/dockerlab/sites:ro" \
    -v "${TMP_DIR}/static:/var/www/static:ro" \
    -v "${TMP_DIR}/site-a:/var/www/site-a:ro" \
    -v "${TMP_DIR}/site-b:/var/www/site-b:ro" \
    -v "${TMP_DIR}/site-c:/var/www/site-c:ro" \
    "${IMAGE_NAME}" >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-apache")
docker network connect "${NET_A}" "${PREFIX}-apache"
docker network connect "${NET_B}" "${PREFIX}-apache"

echo ""
echo "=== Test 5: Startup & Healthcheck ==="
if wait_for_health "${PREFIX}-apache"; then
    pass "Apache started and /healthz responded 200 OK"
else
    fail "Apache failed healthcheck"
    docker logs "${PREFIX}-apache" >&2 || true
fi

echo ""
echo "=== Test 6 & 12: Static Site & Unknown Host ==="
assert_eq "Static site serves HTML" "$(http_get_body "${PREFIX}-apache" "static.local" "/")" "<h1>DockerLab Apache Static OK</h1>"
assert_eq "Static site blocks /.env (403)" "$(http_get_code "${PREFIX}-apache" "static.local" "/.env")" "403"
assert_eq "Static site blocks /uploads/shell.php (403)" "$(http_get_code "${PREFIX}-apache" "static.local" "/uploads/shell.php")" "403"
assert_eq "Unknown Host catch-all returns 404" "$(http_get_code "${PREFIX}-apache" "unknown.local" "/")" "404"

HDRS="$(http_get_headers "${PREFIX}-apache" "static.local" "/")"
printf '%s\n' "${HDRS}" | grep -iq 'X-Content-Type-Options: nosniff' \
    && pass "Security header present (X-Content-Type-Options: nosniff)" \
    || fail "Missing X-Content-Type-Options header"

echo ""
echo "=== Test 7-11: PHP-FPM 8.3, 8.4, 8.5 & Multi-Project & PATH_INFO ==="
BODY_A="$(http_get_body "${PREFIX}-apache" "site-a.local" "/index.php/hello/world")"
BODY_B="$(http_get_body "${PREFIX}-apache" "site-b.local" "/")"
BODY_C="$(http_get_body "${PREFIX}-apache" "site-c.local" "/")"
[[ "${BODY_A}" == "SITE=site-a|PHP=8.3."* && "${BODY_A}" == *"PATH_INFO=/hello/world"* ]] \
    && pass "site-a.local -> PHP 8.3 + PATH_INFO (${BODY_A})" \
    || fail "site-a.local failed: ${BODY_A}"
[[ "${BODY_B}" == "SITE=site-b|PHP=8.5."* ]] \
    && pass "site-b.local -> PHP 8.5 (${BODY_B})" \
    || fail "site-b.local failed: ${BODY_B}"
[[ "${BODY_C}" == "SITE=site-c|PHP=8.4."* ]] \
    && pass "site-c.local -> PHP 8.4 (${BODY_C})" \
    || fail "site-c.local failed: ${BODY_C}"

echo ""
echo "=== Reverse Proxy Test ==="
assert_eq "Apache reverse proxy forwards headers" "$(http_get_body "${PREFIX}-apache" "proxy.local" "/")" "APACHE_PROXY_OK|host=proxy.local|xfp=http"

echo ""
echo "=== Test 13-14: Security Blocking ==="
for p in /.env /.git/config /composer.json /composer.lock /wp-config.php /uploads/evil.php /uploads/evil.php/extra /storage/app/public/evil.php; do
    assert_eq "PHP site blocks ${p} (403)" "$(http_get_code "${PREFIX}-apache" "site-a.local" "${p}")" "403"
done

echo ""
echo "=== Test 15: Upstream Failure Isolation ==="
docker stop "${PREFIX}-php85" >/dev/null
ISO_A="$(http_get_body "${PREFIX}-apache" "site-a.local" "/")"
ISO_B_CODE="$(http_get_code "${PREFIX}-apache" "site-b.local" "/")"
[[ "${ISO_A}" == "SITE=site-a|PHP=8.3."* ]] \
    && pass "site-a.local unaffected when site-b upstream stops" \
    || fail "site-a broken when site-b stopped: ${ISO_A}"
# Apache mod_proxy_fcgi returns 500 on DNS failure for a stopped container, or 503 when TCP refused
if [[ "${ISO_B_CODE}" == "500" || "${ISO_B_CODE}" == "503" ]]; then
    pass "site-b.local returns ${ISO_B_CODE} (upstream error) while stopped"
else
    fail "site-b.local unexpected status while stopped: expected 500 or 503, got '${ISO_B_CODE}'"
fi
docker start "${PREFIX}-php85" >/dev/null
sleep 1

echo ""
echo "=== Test 16: Graceful Reload & Restart Resilience ==="
docker exec "${PREFIX}-apache" httpd -k graceful >/dev/null 2>&1 \
    && pass "httpd -k graceful succeeded" \
    || fail "httpd -k graceful failed"
sleep 1
docker restart "${PREFIX}-apache" >/dev/null
if wait_for_health "${PREFIX}-apache"; then
    RST_A="$(http_get_body "${PREFIX}-apache" "site-a.local" "/")"
    RST_B="$(http_get_body "${PREFIX}-apache" "site-b.local" "/")"
    [[ "${RST_A}" == "SITE=site-a|PHP=8.3."* && "${RST_B}" == "SITE=site-b|PHP=8.5."* ]] \
        && pass "Both sites reachable after Apache restart" \
        || fail "Sites failed after Apache restart: A='${RST_A}' B='${RST_B}'"
else
    fail "Apache failed healthcheck after restart"
fi

echo ""
echo "=== Test 17: Network Isolation ==="
if docker exec "${PREFIX}-php83" php -r '$s=@fsockopen("'"${PREFIX}-php85"'",9000,$e,$m,2); exit($s?0:1);'; then
    fail "NETWORK ISOLATION BREACH: php83 reached php85 across private networks!"
else
    pass "Confirmed php83 (NET_A) cannot reach php85 (NET_B)"
fi

echo ""
echo "=== Test 18: Coexistence with dockerlab/nginx:stable (8082 & 8088 simultaneously) ==="
if docker image inspect dockerlab/nginx:stable >/dev/null 2>&1; then
    docker run -d --name "${PREFIX}-nginx" -p 127.0.0.1:8088:80 dockerlab/nginx:stable >/dev/null
    CREATED_CONTAINERS+=("${PREFIX}-nginx")
    sleep 1
    AP_OK="$(docker exec "${PREFIX}-apache" wget -qO- http://127.0.0.1/healthz 2>/dev/null || true)"
    NG_OK="$(docker exec "${PREFIX}-nginx" wget -qO- http://127.0.0.1/healthz 2>/dev/null || true)"
    if [[ "${AP_OK}" == "ok" && "${NG_OK}" == "ok" ]]; then
        pass "Apache (127.0.0.1:8082) and Nginx (127.0.0.1:8088) run simultaneously with zero port conflict"
    else
        fail "Coexistence failed: apache='${AP_OK}' nginx='${NG_OK}'"
    fi
else
    printf '[SKIP] dockerlab/nginx:stable not found locally\n'
fi

echo ""
echo "=========================================="
echo "APACHE TEST SUMMARY: ${PASS} PASSED, ${FAIL} FAILED"
echo "=========================================="
exit "${FAIL}"
