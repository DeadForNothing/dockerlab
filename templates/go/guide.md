# Stack Guide: go

Modular Go stack (`net/http`, `Gin`, `Fiber`, `Echo`, `Chi`) on pinned `golang:1.27.5-alpine`
with `webserver: none` and shared module/build cache volumes owned by `1000:1000`.

## Quick Commands
```bash
dev create go my-api --db postgres
dev create go my-api --db mariadb
dev create go my-api --db none --mode empty
dev run my-api tidy
dev run my-api build
dev run my-api test
dev run my-api shell
```

## Key Practical Notes
- **Shared cache volumes:** `dockerlab_go_mod_cache` (`/go-cache/pkg/mod`) and `dockerlab_go_build_cache`
  (`/go-cache/build`) are shared across Go projects. `dev` ensures `1000:1000` ownership automatically
  without host `sudo`.
- **Database options:** Supports `--db postgres` (`DATABASE_URL=postgresql://...`), `--db mariadb`
  (`mysql://...`), and `--db none`. Archive/restore uses `pg_dump`/`psql` or `mariadb-dump`/`mariadb` automatically.
- **Hot-reload with `air`:** Set `APP_CMD=go run github.com/air-verse/air@latest` in project root `.env`
  and run `dev restart <name>`.
- **Optional worker:** Enable `profiles: [worker]` in `dockerlab.yml`, then `dev sync <name> && dev restart <name>`.
- **Proxy safety:** Hooks unset `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY` inside build containers so Docker Desktop
  routes module downloads transparently.
