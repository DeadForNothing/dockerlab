# DockerLab Independent Apache Infrastructure

Reusable, standalone Apache 2.4 (`httpd:2.4.72-alpine` -> `dockerlab/apache:stable`) web server and FastCGI proxy for DockerLab.

- **Zero PHP / Zero `mod_php` inside Apache** — runs `mpm_event` and connects dynamically to any DockerLab PHP-FPM image (`8.3`, `8.4`, `8.5`, any profile) via `mod_proxy_fcgi` (`disablereuse=on` for Docker DNS refresh).
- **Coexists with Nginx:** default ports `127.0.0.1:8082` (HTTP) and `127.0.0.1:8444` (HTTPS), separate from Nginx (`8088` / `8443`).
- **Three reusable templates:** `php-site.conf.template`, `static-site.conf.template`, `reverse-proxy.conf.template`.
- **Safe defaults:** `ServerTokens Prod`, `ServerSignature Off`, `TraceEnable Off`, `Options -Indexes`, dotfiles/sensitive files blocked, PHP in `uploads/` and `storage/app/public/` blocked via `LocationMatch`, `SIGWINCH` graceful shutdown, `/healthz` healthcheck.

## Quick Commands

```bash
cd /home/alireza/DockerLab/infrastructure/apache
./scripts/build.sh
./scripts/inspect.sh
./scripts/test.sh
```

Full Persian documentation lives under [../../documentation/apache/README.md](../../documentation/apache/README.md).
