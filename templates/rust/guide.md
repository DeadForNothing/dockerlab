# Stack Guide: rust

Modular Rust stack (`std::net`, `Axum`, `Actix-Web`, `Rocket`, workers) on pinned `rust:1.100.1-bookworm`
with `webserver: none`, shared Cargo registry cache (`1000:1000`), and per-project `src/target`.

## Quick Commands
```bash
dev create rust my-svc --db mariadb
dev create rust my-svc --db postgres
dev create rust my-svc --db none --mode empty
dev run my-svc check
dev run my-svc build
dev run my-svc test
dev run my-svc clean-target
dev run my-svc shell
```

## Key Practical Notes
- **Shared Cargo cache vs per-project target:**
  - `CARGO_HOME=/cargo-cache` maps to `dockerlab_cargo_cache` (auto-initialized to `1000:1000`).
  - `CARGO_TARGET_DIR=/app/target` stays inside `./src/target` (gitignored) per project.
- **Reclaim SSD space before archiving:** Always run `dev run <name> clean-target` before
  `dev archive <name> --dump-db` — it safely deletes only `<project>/src/target` while preserving
  source code and `dockerlab_cargo_cache`.
- **C / SSL crates:** `rust:1.100.1-bookworm` includes `buildpack-deps` tooling; if a future crate needs
  extra system headers like `pkg-config` or `libssl-dev`, prefer one shared `dockerlab/rust:stable` image.
- **Hot-reload:** Install `cargo-watch` or `bacon` into the shared cache volume and set `APP_CMD=cargo watch -x run`.
- **Optional worker:** Set `WORKER_CMD` in root `.env`, add `profiles: [worker]` in `dockerlab.yml`,
  then run `dev sync <name> && dev restart <name>`.
