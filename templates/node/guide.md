# Stack Guide: node

Modular Node.js stack (`Express`, `Fastify`, `NestJS`, `Next.js`, `Nuxt`, `React/Vite`) on the
pinned `node:24.24.0-alpine` image with `webserver: none` and `node_modules` owned by `1000:1000`.

## Quick Commands
```bash
dev create node my-api --mode fresh
dev create node my-api --db postgres
dev create node my-web --db none
dev run my-api install
dev run my-api build
dev run my-api test
dev run my-api shell
```

## Key Practical Notes
- **Runtime & hot-reload:** Starter uses `node --watch --env-file-if-exists=.env server.mjs` and detects
  bind-mounted edits on WSL2 without container restarts.
- **Custom port / command:** Set `APP_INTERNAL_PORT` and `APP_CMD` in project root `.env` (for example,
  Vite/Next/Nuxt apps listening on a custom port).
- **DB-less frontends:** Pass `--db none` when creating pure frontend projects (`DATABASE_URL` stays empty
  and `archive --dump-db` skips cleanly).
- **`src/.env`:** Infra keys plus URL-encoded `DATABASE_URL` / `REDIS_URL` are synced with mode `0600`;
  `APP_SECRET` and custom keys are always preserved.
- **Optional worker:** Enable `profiles: [worker]` in `dockerlab.yml`, then `dev sync <name> && dev restart <name>`.
