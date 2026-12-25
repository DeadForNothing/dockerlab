#!/usr/bin/env bash
set -euo pipefail

# Safely creates an isolated PostgreSQL database and role/user for a single DockerLab project.
# Never drops databases or roles, and never prints admin passwords.
#
# Usage:
#   create-project-pg-db.sh <db_name> <db_user> [db_password]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/../../.env"
CONTAINER_NAME="${POSTGRES_CONTAINER_NAME:-dockerlab-postgres}"

if [[ "$#" -lt 2 || "$#" -gt 3 ]]; then
    echo "Usage: $0 <db_name> <db_user> [db_password]" >&2
    exit 1
fi

DB_NAME="$1"
DB_USER="$2"
DB_PASS="${3:-}"

if [[ ! "${DB_NAME}" =~ ^[a-zA-Z0-9_]{1,63}$ ]]; then
    echo "[ERROR] Invalid database name '${DB_NAME}' (allowed: letters, digits, underscore, max 63)." >&2
    exit 1
fi
if [[ ! "${DB_USER}" =~ ^[a-zA-Z0-9_]{1,63}$ ]]; then
    echo "[ERROR] Invalid database user '${DB_USER}' (allowed: letters, digits, underscore, max 63)." >&2
    exit 1
fi

if [[ -z "${DB_PASS}" ]]; then
    DB_PASS="$(python3 -c 'import secrets, string; alphabet=string.ascii_letters+string.digits; print("".join(secrets.choice(alphabet) for _ in range(28)))')"
fi

if [[ ! -f "${ENV_FILE}" ]]; then
    echo "[ERROR] Missing ${ENV_FILE}. Create it from .env.example first." >&2
    exit 1
fi

read_env() {
    grep -E "^$1=" "${ENV_FILE}" | tail -n 1 | cut -d= -f2- || true
}

ADMIN_USER="$(read_env POSTGRES_USER)"
ADMIN_USER="${ADMIN_USER:-postgres}"
ADMIN_DB="$(read_env POSTGRES_DB)"
ADMIN_DB="${ADMIN_DB:-postgres}"
ADMIN_PASS="$(read_env POSTGRES_PASSWORD)"
if [[ -z "${ADMIN_PASS}" ]]; then
    echo "[ERROR] POSTGRES_PASSWORD is empty in ${ENV_FILE}." >&2
    exit 1
fi

# Escape single quotes for SQL literal safety
SQL_PASS="${DB_PASS//\'/\'\'}"

docker exec -i -e "PGPASSWORD=${ADMIN_PASS}" "${CONTAINER_NAME}" \
    psql -v ON_ERROR_STOP=1 -U "${ADMIN_USER}" -d "${ADMIN_DB}" <<SQL
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', '${DB_USER}', '${SQL_PASS}')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '${DB_USER}')\gexec

SELECT format('ALTER ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE', '${DB_USER}', '${SQL_PASS}')\gexec

SELECT format('CREATE DATABASE %I OWNER %I ENCODING ''UTF8'' TEMPLATE template0', '${DB_NAME}', '${DB_USER}')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = '${DB_NAME}')\gexec

REVOKE ALL ON DATABASE "${DB_NAME}" FROM PUBLIC;
GRANT ALL PRIVILEGES ON DATABASE "${DB_NAME}" TO "${DB_USER}";
SQL

docker exec -i -e "PGPASSWORD=${ADMIN_PASS}" "${CONTAINER_NAME}" \
    psql -v ON_ERROR_STOP=1 -U "${ADMIN_USER}" -d "${DB_NAME}" <<SQL
ALTER SCHEMA public OWNER TO "${DB_USER}";
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT ALL ON SCHEMA public TO "${DB_USER}";
SQL

echo "[OK] PostgreSQL database '${DB_NAME}' and role '${DB_USER}' are ready (UTF8, isolated exclusively to '${DB_NAME}')."
if [[ "$#" -eq 2 ]]; then
    echo "[INFO] Generated password (store in project's .env, never in Git): ${DB_PASS}"
fi
