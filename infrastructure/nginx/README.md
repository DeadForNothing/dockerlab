# DockerLab Independent Nginx Infrastructure

Reusable, standalone Nginx (`1.30.9-alpine` -> `dockerlab/nginx:stable`) web server and reverse proxy for DockerLab.

- **Zero PHP inside Nginx** — connects dynamically to any DockerLab PHP-FPM image (`8.3`, `8.4`, `8.5`, any profile) over Docker DNS (`127.0.0.11`).
- **Three reusable templates:** `php-site.conf.template`, `static-site.conf.template`, `reverse-proxy.conf.template`.
- **Safe defaults:** `server_tokens off`, hidden/sensitive files blocked, PHP execution blocked in `uploads/` and `storage/app/public/`, graceful `SIGQUIT`, built-in `/healthz` healthcheck.
- **Conflict-free default ports:** `127.0.0.1:8088` (HTTP) and `127.0.0.1:8443` (HTTPS), overridable via `.env`.

## Quick Commands

```bash
cd /home/alireza/DockerLab/infrastructure/nginx
./scripts/build.sh
./scripts/test.sh
./scripts/inspect.sh
```

Full Persian documentation lives under [../../documentation/nginx/README.md](../../documentation/nginx/README.md).
