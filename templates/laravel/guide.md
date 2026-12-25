# Stack Guide: laravel

Modular Laravel stack using shared `dockerlab/php:{8.3,8.4,8.5}` images, independent `nginx` or
`apache` (`DocumentRoot` = `/var/www/html/public`), and optional `vite`, `queue`, and `scheduler` profiles.

## Quick Commands
```bash
dev create laravel my-app --web nginx --runtime-version 8.4
dev create laravel my-app --db postgres --extra-port vite=5174
dev run my-app migrate
dev run my-app optimize-clear
dev run my-app test
dev run my-app tinker
dev run my-app npm-build
```

## Key Practical Notes
- **`src/.env` & `APP_KEY`:** `dev sync` updates only infrastructure keys (`DB_*`, `REDIS_*`, `APP_URL`)
  inside `src/.env` (mode `0600`) while preserving `APP_KEY` and all custom user variables.
- **Optional profiles:** Toggle `vite`, `queue`, and `scheduler` in `dockerlab.yml`:
  ```yaml
  profiles: [vite, queue, scheduler]
  ```
  Then apply with `dev sync <name> && dev restart <name>` (disabled profile containers are removed cleanly).
- **Databases:** Supports `--db mariadb` (sets `DB_CONNECTION=mysql`), `--db postgres` (`DB_CONNECTION=pgsql`),
  and `--db none` (leaves `DB_CONNECTION` empty).
- **Node/Vite:** Uses the pinned `node:24.24.0-alpine` image with no per-project image build.
