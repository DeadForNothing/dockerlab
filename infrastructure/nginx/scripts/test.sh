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
PREFIX="dlab-nginx-test-${RUN_ID}"

TMP_DIR="$(mktemp -d)"
NET_A="${PREFIX}-net-a"
NET_B="${PREFIX}-net-b"
NET_SHARED="${PREFIX}-shared"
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
    local tpl="$1"
    local out="$2"
    shift 2
    python3 - "${tpl}" "${out}" "$@" <<'PY'
import sys
tpl_path, out_path = sys.argv[1], sys.argv[2]
with open(tpl_path, "r", encoding="utf-8") as f:
    text = f.read()
for pair in sys.argv[3:]:
    k, v = pair.split("=", 1)
    text = text.replace("${" + k + "}", v)
with open(out_path, "w", encoding="utf-8") as f:
    f.write(text)
PY
}

if ! docker_image_exists "${IMAGE_NAME}"; then
    log_error "Image ${IMAGE_NAME} not found. Run ./scripts/build.sh first."
    exit 1
fi

echo "=== Test 1: Image Build, Version, No-PHP, and nginx -t ==="
NGINX_VER="$(docker run --rm --entrypoint nginx "${IMAGE_NAME}" -v 2>&1)"
pass "Nginx image present: ${NGINX_VER}"
if docker run --rm --entrypoint sh "${IMAGE_NAME}" -c 'command -v php >/dev/null 2>&1'; then
    fail "PHP binary MUST NOT exist inside Nginx image"
else
    pass "Confirmed zero PHP binary inside Nginx image"
fi
docker run --rm --entrypoint nginx "${IMAGE_NAME}" -t >/dev/null 2>&1 \
    && pass "Base nginx -t succeeded" \
    || fail "Base nginx -t failed"

# Prepare isolated test sites, configs, and networks
mkdir -p "${TMP_DIR}/sites" "${TMP_DIR}/static/uploads" "${TMP_DIR}/site-a/uploads" "${TMP_DIR}/site-b" "${TMP_DIR}/site-profile"

printf '<h1>DockerLab Static OK</h1>\n' > "${TMP_DIR}/static/index.html"
printf 'SECRET=do-not-expose\n' > "${TMP_DIR}/static/.env"
printf '<?php echo "bad";' > "${TMP_DIR}/static/uploads/shell.php"
printf 'body { color: #222; }\n' > "${TMP_DIR}/static/app.css"

cat > "${TMP_DIR}/site-a/index.php" <<'PHP'
<?php
header('Content-Type: text/plain');
echo "SITE=site-a|PHP=" . PHP_VERSION;
PHP
printf '<?php echo "blocked";' > "${TMP_DIR}/site-a/uploads/evil.php"
printf 'SECRET=top\n' > "${TMP_DIR}/site-a/.env"

cat > "${TMP_DIR}/site-b/index.php" <<'PHP'
<?php
header('Content-Type: text/plain');
echo "SITE=site-b|PHP=" . PHP_VERSION;
PHP

cat > "${TMP_DIR}/site-profile/index.php" <<'PHP'
<?php
header('Content-Type: text/plain');
echo "PHP=" . PHP_VERSION . "|redis=" . (extension_loaded('redis') ? '1' : '0') . "|imagick=" . (extension_loaded('imagick') ? '1' : '0') . "|soap=" . (extension_loaded('soap') ? '1' : '0') . "|xdebug=" . (extension_loaded('xdebug') ? '1' : '0');
PHP

render_template "${DOCKERLAB_NGINX_ROOT}/templates/static-site.conf.template" "${TMP_DIR}/sites/static.conf" \
    "SERVER_NAME=static.local" \
    "SITE_SLUG=static" \
    "DOCUMENT_ROOT=/var/www/static" \
    "TRY_FILES_FALLBACK==404"

render_template "${DOCKERLAB_NGINX_ROOT}/templates/reverse-proxy.conf.template" "${TMP_DIR}/sites/proxy.conf" \
    "SERVER_NAME=proxy.local" \
    "SITE_SLUG=proxy" \
    "UPSTREAM_URL=http://${PREFIX}-backend:8000" \
    "CLIENT_MAX_BODY=16M"

render_template "${DOCKERLAB_NGINX_ROOT}/templates/php-site.conf.template" "${TMP_DIR}/sites/site-a.conf" \
    "SERVER_NAME=site-a.local" \
    "SITE_SLUG=site-a" \
    "DOCUMENT_ROOT=/var/www/site-a" \
    "PHP_FPM_HOST=${PREFIX}-php83" \
    "PHP_FPM_PORT=9000" \
    "CLIENT_MAX_BODY=64M"

render_template "${DOCKERLAB_NGINX_ROOT}/templates/php-site.conf.template" "${TMP_DIR}/sites/site-b.conf" \
    "SERVER_NAME=site-b.local" \
    "SITE_SLUG=site-b" \
    "DOCUMENT_ROOT=/var/www/site-b" \
    "PHP_FPM_HOST=${PREFIX}-php85" \
    "PHP_FPM_PORT=9000" \
    "CLIENT_MAX_BODY=64M"

render_template "${DOCKERLAB_NGINX_ROOT}/templates/php-site.conf.template" "${TMP_DIR}/sites/site-84.conf" \
    "SERVER_NAME=site-84.local" \
    "SITE_SLUG=site-84" \
    "DOCUMENT_ROOT=/var/www/site-profile" \
    "PHP_FPM_HOST=${PREFIX}-php84" \
    "PHP_FPM_PORT=9000" \
    "CLIENT_MAX_BODY=64M"

# Create isolated test networks (no volume creation!)
docker network create --label com.dockerlab.test=true "${NET_A}" >/dev/null
CREATED_NETWORKS+=("${NET_A}")
docker network create --label com.dockerlab.test=true "${NET_B}" >/dev/null
CREATED_NETWORKS+=("${NET_B}")
docker network create --label com.dockerlab.test=true "${NET_SHARED}" >/dev/null
CREATED_NETWORKS+=("${NET_SHARED}")

# Start PHP-FPM 8.3 (only on NET_A), PHP-FPM 8.5 (only on NET_B), PHP-FPM 8.4 (on NET_SHARED)
docker run -d --name "${PREFIX}-php83" --network "${NET_A}" \
    -v "${TMP_DIR}/site-a:/var/www/site-a:ro" dockerlab/php:8.3-base >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-php83")

docker run -d --name "${PREFIX}-php85" --network "${NET_B}" \
    -v "${TMP_DIR}/site-b:/var/www/site-b:ro" dockerlab/php:8.5-base >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-php85")

docker run -d --name "${PREFIX}-php84" --network "${NET_SHARED}" \
    -v "${TMP_DIR}/site-profile:/var/www/site-profile:ro" dockerlab/php:8.4-full >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-php84")

# Lightweight HTTP backend for reverse proxy test (reuses existing local PHP image)
cat > "${TMP_DIR}/backend.php" <<'PHP'
<?php
header('Content-Type: text/plain');
echo "PROXY_OK|host=" . ($_SERVER['HTTP_HOST'] ?? '') . "|xfp=" . ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '');
PHP
docker run -d --name "${PREFIX}-backend" --network "${NET_SHARED}" \
    -v "${TMP_DIR}/backend.php:/backend.php:ro" \
    --entrypoint php dockerlab/php:8.4-base -S 0.0.0.0:8000 /backend.php >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-backend")

# Start ONE Nginx container connected to NET_SHARED, then attach NET_A and NET_B
docker run -d --name "${PREFIX}-nginx" --network "${NET_SHARED}" \
    -v "${TMP_DIR}/sites:/etc/nginx/sites:ro" \
    -v "${TMP_DIR}/static:/var/www/static:ro" \
    -v "${TMP_DIR}/site-a:/var/www/site-a:ro" \
    -v "${TMP_DIR}/site-b:/var/www/site-b:ro" \
    -v "${TMP_DIR}/site-profile:/var/www/site-profile:ro" \
    "${IMAGE_NAME}" >/dev/null
CREATED_CONTAINERS+=("${PREFIX}-nginx")
docker network connect "${NET_A}" "${PREFIX}-nginx"
docker network connect "${NET_B}" "${PREFIX}-nginx"

if wait_for_health "${PREFIX}-nginx"; then
    pass "Healthcheck endpoint (/healthz) responded 200 OK"
else
    fail "Healthcheck endpoint failed"
    docker logs "${PREFIX}-nginx" >&2 || true
fi

# Unknown host catch-all returns 404
UNKNOWN_CODE="$(docker exec "${PREFIX}-nginx" curl -s -o /dev/null -w '%{http_code}' -H 'Host: unknown.local' http://127.0.0.1/)"
assert_eq "Unknown Host catch-all returns 404" "${UNKNOWN_CODE}" "404"

echo ""
echo "=== Test 2: Static Website + Security Headers + Blocking ==="
STATIC_BODY="$(docker exec "${PREFIX}-nginx" curl -s -H 'Host: static.local' http://127.0.0.1/)"
assert_eq "Static site serves HTML" "${STATIC_BODY}" "<h1>DockerLab Static OK</h1>"
ENV_CODE="$(docker exec "${PREFIX}-nginx" curl -s -o /dev/null -w '%{http_code}' -H 'Host: static.local' http://127.0.0.1/.env)"
assert_eq "Static site blocks /.env (403)" "${ENV_CODE}" "403"
UP_CODE="$(docker exec "${PREFIX}-nginx" curl -s -o /dev/null -w '%{http_code}' -H 'Host: static.local' http://127.0.0.1/uploads/shell.php)"
assert_eq "Static site blocks /uploads/shell.php (403)" "${UP_CODE}" "403"
SEC_HDR="$(docker exec "${PREFIX}-nginx" curl -sI -H 'Host: static.local' http://127.0.0.1/ | tr -d '\r' | grep -i '^X-Content-Type-Options:' || true)"
if [[ "${SEC_HDR,,}" == *"nosniff"* ]]; then
    pass "Security header present (${SEC_HDR})"
else
    fail "Missing X-Content-Type-Options header"
fi

echo ""
echo "=== Test 3: Reverse Proxy ==="
PROXY_BODY="$(docker exec "${PREFIX}-nginx" curl -s -H 'Host: proxy.local' http://127.0.0.1/)"
assert_eq "Reverse proxy forwards headers" "${PROXY_BODY}" "PROXY_OK|host=proxy.local|xfp=http"

echo ""
echo "=== Test 4 & 5 & 7: Multi-Project PHP 8.3 + PHP 8.5 + PHP 8.4 + Upload Security ==="
RESP_A="$(docker exec "${PREFIX}-nginx" curl -s -H 'Host: site-a.local' http://127.0.0.1/)"
RESP_B="$(docker exec "${PREFIX}-nginx" curl -s -H 'Host: site-b.local' http://127.0.0.1/)"
RESP_84="$(docker exec "${PREFIX}-nginx" curl -s -H 'Host: site-84.local' http://127.0.0.1/)"
[[ "${RESP_A}" == "SITE=site-a|PHP=8.3."* ]] && pass "site-a.local -> PHP 8.3 (${RESP_A})" || fail "site-a.local failed: ${RESP_A}"
[[ "${RESP_B}" == "SITE=site-b|PHP=8.5."* ]] && pass "site-b.local -> PHP 8.5 (${RESP_B})" || fail "site-b.local failed: ${RESP_B}"
[[ "${RESP_84}" == "PHP=8.4."* && "${RESP_84}" == *"redis=1|imagick=1|soap=1|xdebug=1" ]] && pass "site-84.local -> PHP 8.4 full (${RESP_84})" || fail "site-84.local failed: ${RESP_84}"

A_ENV_CODE="$(docker exec "${PREFIX}-nginx" curl -s -o /dev/null -w '%{http_code}' -H 'Host: site-a.local' http://127.0.0.1/.env)"
A_UP_CODE="$(docker exec "${PREFIX}-nginx" curl -s -o /dev/null -w '%{http_code}' -H 'Host: site-a.local' http://127.0.0.1/uploads/evil.php)"
assert_eq "PHP site blocks /.env (403)" "${A_ENV_CODE}" "403"
assert_eq "PHP site blocks PHP in /uploads/ (403)" "${A_UP_CODE}" "403"

echo ""
echo "=== Test 6: All PHP Profile Images Behind Nginx (base, wordpress, redis, imagick, development, full) ==="
for prof in base wordpress redis imagick development full; do
    cname="${PREFIX}-prof-${prof}"
    docker run -d --name "${cname}" --network "${NET_SHARED}" \
        -v "${TMP_DIR}/site-profile:/var/www/site-profile:ro" \
        "dockerlab/php:8.4-${prof}" >/dev/null
    CREATED_CONTAINERS+=("${cname}")
    render_template "${DOCKERLAB_NGINX_ROOT}/templates/php-site.conf.template" "${TMP_DIR}/sites/prof-${prof}.conf" \
        "SERVER_NAME=prof-${prof}.local" \
        "SITE_SLUG=prof-${prof}" \
        "DOCUMENT_ROOT=/var/www/site-profile" \
        "PHP_FPM_HOST=${cname}" \
        "PHP_FPM_PORT=9000" \
        "CLIENT_MAX_BODY=64M"
done
docker exec "${PREFIX}-nginx" nginx -s reload >/dev/null
sleep 1
for prof in base wordpress redis imagick development full; do
    pbody="$(docker exec "${PREFIX}-nginx" curl -s -H "Host: prof-${prof}.local" http://127.0.0.1/)"
    [[ "${pbody}" == "PHP=8.4."* ]] && pass "Profile 8.4-${prof} served via Nginx (${pbody})" || fail "Profile 8.4-${prof} failed: ${pbody}"
    docker rm -f "${PREFIX}-prof-${prof}" >/dev/null 2>&1 || true
done

echo ""
echo "=== Test 8: Configuration / Upstream Isolation ==="
docker stop "${PREFIX}-php85" >/dev/null
ISO_A="$(docker exec "${PREFIX}-nginx" curl -s -H 'Host: site-a.local' http://127.0.0.1/)"
ISO_B_CODE="$(docker exec "${PREFIX}-nginx" curl -s -o /dev/null -w '%{http_code}' -H 'Host: site-b.local' http://127.0.0.1/)"
[[ "${ISO_A}" == "SITE=site-a|PHP=8.3."* ]] && pass "site-a.local unaffected when site-b upstream stops (${ISO_A})" || fail "site-a broken when site-b stopped: ${ISO_A}"
assert_eq "site-b.local returns 502 while stopped" "${ISO_B_CODE}" "502"
docker start "${PREFIX}-php85" >/dev/null
sleep 2

echo ""
echo "=== Test 9: Network Isolation ==="
if docker exec "${PREFIX}-php83" php -r '$s=@fsockopen("'"${PREFIX}-php85"'",9000,$e,$m,2); exit($s?0:1);'; then
    fail "NETWORK ISOLATION BREACH: php83 reached php85 across private networks!"
else
    pass "Confirmed php83 (NET_A) cannot reach php85 (NET_B)"
fi

echo ""
echo "=== Test 10: Nginx Restart Resilience ==="
docker restart "${PREFIX}-nginx" >/dev/null
if wait_for_health "${PREFIX}-nginx"; then
    RST_A="$(docker exec "${PREFIX}-nginx" curl -s -H 'Host: site-a.local' http://127.0.0.1/)"
    RST_B="$(docker exec "${PREFIX}-nginx" curl -s -H 'Host: site-b.local' http://127.0.0.1/)"
    [[ "${RST_A}" == "SITE=site-a|PHP=8.3."* && "${RST_B}" == "SITE=site-b|PHP=8.5."* ]] \
        && pass "Both sites reachable after Nginx restart" \
        || fail "Sites failed after restart: A='${RST_A}' B='${RST_B}'"
else
    fail "Nginx did not recover healthcheck after restart"
fi

echo ""
echo "=== HTTPS Test ==="
if ls "${DOCKERLAB_NGINX_ROOT}/ssl/"*.pem >/dev/null 2>&1 || ls "${DOCKERLAB_NGINX_ROOT}/ssl/"*.crt >/dev/null 2>&1; then
    pass "Local SSL certificate detected in ssl/ (configure vhost block to activate)"
else
    printf '[SKIP] HTTPS live test skipped (no local mkcert certificate installed in ssl/; OS trust store untouched)\n'
fi

echo ""
echo "=========================================="
echo "NGINX TEST SUMMARY: ${PASS} PASSED, ${FAIL} FAILED"
echo "=========================================="
exit "${FAIL}"
