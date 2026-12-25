# Stack Guide: wordpress

Modular WordPress stack on shared `dockerlab/php:{8.3,8.4,8.5}` images with an independent
`nginx` or `apache` container (no PHP inside webservers) and shared MariaDB + Redis.

## Quick Commands
```bash
dev create wordpress my-site --web nginx --runtime-version 8.4
dev create wordpress my-site --web apache --runtime-version 8.5 --mode empty
dev run my-site cron
dev php check my-site
dev php enable xdebug my-site && dev restart my-site
```

## Key Practical Notes
- **Database:** Allows only `mariadb` (`--db postgres` and `--db none` are rejected cleanly).
- **Config location:** `wp-config.docker.php` lives outside the web root and reads credentials via `getenv()`.
- **Permalinks (WooCommerce / custom routes):** After enabling plugins like WooCommerce, open
  **Settings -> Permalinks -> Save Changes** once so rewrite rules take effect.
- **WP-Cron:** Run scheduled tasks on demand with `dev run <name> cron`.
- **Switch PHP or webserver:** Edit `runtimes.php.version` (`8.3`/`8.4`/`8.5`) or `webserver.type`
  (`nginx`/`apache`) in `dockerlab.yml`, then run `dev sync <name> && dev restart <name>`.
- **Redis Object Cache:** Shared Redis credentials and unique `REDIS_PREFIX` are synced automatically.
