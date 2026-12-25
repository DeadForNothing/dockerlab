# Shared Database Upgrade & Rollback Guide (MariaDB & PostgreSQL)

This guide covers safe, in-family upgrades for DockerLab's shared database containers (`dockerlab-mariadb` and `dockerlab-postgres`) defined in `infrastructure/compose.yml`.

> **Safety rules:** NEVER run `docker compose down -v`, `docker volume prune`, `docker system prune -a`, `docker system prune --volumes`, or `docker builder prune`. Always keep the previous persistent volume intact until every active project is verified.

---

## 1. Minor / Patch Upgrades vs Major Upgrades

| Scenario | Example | Strategy |
|---|---|---|
| **MariaDB Patch / Minor** (same series) | `11.8.10` → `11.8.x` | Back up, update pinned tag in `infrastructure/compose.yml` / `.env` / `services.json`, recreate container, run `mariadb-upgrade`. |
| **MariaDB Major** (new series) | `10.11.x` → `11.8.x` | Back up all DBs (`mariadb-dump --all-databases`). Test in `local-db` first (`dev create ... --db-version`), or migrate to a **new** named volume and keep the old volume for rollback. |
| **PostgreSQL Minor** (same major) | `18.7-alpine` → `18.x-alpine` | Back up with `pg_dumpall`, update pinned tag, recreate container (on-disk format is compatible within the same major). |
| **PostgreSQL Major** (new major) | `17.x-alpine` → `18.7-alpine` | **Requires logical dump/restore (or `pg_upgrade`) into a NEW volume.** On-disk clusters are incompatible across majors. |

### Critical PostgreSQL Mount Path Change (`<= 17` vs `>= 18`)

- **PostgreSQL `<= 17`:** mount the volume at `/var/lib/postgresql/data`
- **PostgreSQL `>= 18`:** mount the volume at `/var/lib/postgresql` (data lives at `/var/lib/postgresql/18/docker`)

DockerLab's `local-db` profiles pick the right mount path automatically (`cli/core/image_policy.py:db_volume_mount_path`). For shared `dockerlab-postgres`, always verify the volume target in `infrastructure/compose.yml` before switching major versions.

---

## 2. Pre-Upgrade Full Backup Checklist

Run these commands from `~/DockerLab` and confirm every backup file is mode `0600`:

```bash
BACKUP_DIR="$HOME/.dockerlab/backups/shared-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

# MariaDB full logical backup (never print root password)
source <(grep -E '^MARIADB_ROOT_PASSWORD=' infrastructure/.env)
docker exec -e MYSQL_PWD="$MARIADB_ROOT_PASSWORD" dockerlab-mariadb \
  mariadb-dump -u root --all-databases --single-transaction --routines --triggers --events \
  | gzip > "$BACKUP_DIR/mariadb-all.sql.gz"
unset MARIADB_ROOT_PASSWORD
chmod 600 "$BACKUP_DIR/mariadb-all.sql.gz"

# PostgreSQL full logical backup (only if dockerlab-postgres is running)
if docker ps --format '{{.Names}}' | grep -qx dockerlab-postgres; then
  source <(grep -E '^POSTGRES_(USER|PASSWORD)=' infrastructure/.env)
  docker exec -e PGPASSWORD="$POSTGRES_PASSWORD" dockerlab-postgres \
    pg_dumpall -U "${POSTGRES_USER:-postgres}" --clean --if-exists \
    | gzip > "$BACKUP_DIR/postgres-all.sql.gz"
  unset POSTGRES_PASSWORD POSTGRES_USER
  chmod 600 "$BACKUP_DIR/postgres-all.sql.gz"
fi

ls -la "$BACKUP_DIR"
sha256sum "$BACKUP_DIR"/*.sql.gz > "$BACKUP_DIR/SHA256SUMS"
```

Verify backup files are non-empty and readable (`gzip -t "$BACKUP_DIR"/*.sql.gz`) before continuing.

---

## 3. Performing a Minor / Patch Upgrade

### MariaDB (same major/minor LTS series)

1. Confirm available pinned tags via DockerLab policy:
   ```bash
   dev images tags mariadb --refresh
   ```
2. Update `MARIADB_IMAGE` in `infrastructure/.env` (and default tags in `infrastructure/compose.yml`, `infrastructure/services.json`, and `infrastructure/image-policy.json`).
3. Pull and recreate **only** `mariadb`:
   ```bash
   docker compose -f infrastructure/compose.yml --env-file infrastructure/.env pull mariadb
   docker compose -f infrastructure/compose.yml --env-file infrastructure/.env up -d --no-deps mariadb
   ```
4. Wait until `dev infra status` reports `dockerlab-mariadb` as `healthy`.
5. Run `mariadb-upgrade`:
   ```bash
   source <(grep -E '^MARIADB_ROOT_PASSWORD=' infrastructure/.env)
   docker exec -e MYSQL_PWD="$MARIADB_ROOT_PASSWORD" dockerlab-mariadb \
     mariadb-upgrade -u root
   unset MARIADB_ROOT_PASSWORD
   ```

### PostgreSQL (same major series)

1. Confirm pinned tags:
   ```bash
   dev images tags postgres --refresh
   ```
2. Update `POSTGRES_IMAGE` in `infrastructure/.env` (and defaults in `infrastructure/compose.yml`, `infrastructure/services.json`, and `infrastructure/image-policy.json`).
3. Pull and recreate **only** `postgres`:
   ```bash
   docker compose -f infrastructure/compose.yml --env-file infrastructure/.env --profile postgres pull postgres
   docker compose -f infrastructure/compose.yml --env-file infrastructure/.env --profile postgres up -d --no-deps postgres
   ```

---

## 4. Performing a Major Upgrade (Keep Old Volume!)

1. Take the full logical backup from Section 2.
2. Create a **new** named volume (e.g., `dockerlab_postgres19_data` or `dockerlab_mariadb12_data`) instead of overwriting `dockerlab_postgres_data` / `dockerlab_mariadb_data`.
3. Update the volume name and mount path (`/var/lib/postgresql` for PG `>= 18`, `/var/lib/postgresql/data` for PG `<= 17`) in `infrastructure/compose.yml`.
4. Start the new container, wait until `healthy`, and restore the logical dump:
   ```bash
   # PostgreSQL example
   gzip -dc "$BACKUP_DIR/postgres-all.sql.gz" | \
     docker exec -i -e PGPASSWORD="$POSTGRES_PASSWORD" dockerlab-postgres psql -U postgres
   ```
5. Leave the old volume untouched until every project has passed verification.

---

## 5. Post-Upgrade Verification

```bash
dev infra status
dev list
# Take a fresh snapshot of one active project per engine to confirm dump/restore health:
dev snapshot create <project> --label post-db-upgrade
dev snapshot list <project>
# Check live HTTP responses on active projects (bypass proxy):
curl --noproxy '*' -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:<APP_PORT>/
```

---

## 6. Safe Rollback Procedure

If any issue appears after a **minor/patch** upgrade or **major** migration:

1. **Major upgrade rollback (cleanest):** Stop the service without `-v`, revert `infrastructure/compose.yml` and `infrastructure/.env` back to the **previous image tag, mount path, and previous untouched volume**, and run `up -d --no-deps <service>`.
2. **Minor/patch rollback:** Restore the old image tag in `infrastructure/.env`, recreate `--no-deps`, and (only if on-disk files were altered) re-import the verified `$BACKUP_DIR/*.sql.gz` dump:
   ```bash
   docker compose -f infrastructure/compose.yml --env-file infrastructure/.env up -d --no-deps mariadb
   ```
3. Re-run `dev infra status`, `dev list`, and project HTTP probes to verify recovery.

Only remove a superseded backup or legacy volume after confirming production/local stability, using an explicit single-volume command (`docker volume rm <old_name>`) — never `docker volume prune`.
