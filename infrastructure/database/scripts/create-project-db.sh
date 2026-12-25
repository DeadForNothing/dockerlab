#!/usr/bin/env bash
set -euo pipefail

# Safely creates an isolated MariaDB database and user for a single DockerLab project.
# Never drops databases or users, and never prints root passwords.
#
# Usage:
#   create-project-db.sh <db_name> <db_user> [db_password]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/../../.env"
CONTAINER_NAME="${MARIADB_CONTAINER_NAME:-dockerlab-mariadb}"

if [[ "$#" -lt 2 || "$#" -gt 3 ]]; then
    echo "Usage: $0 <db_name> <db_user> [db_password]" >&2
    exit 1
fi

DB_NAME="$1"
DB_USER="$2"
DB_PASS="${3:-}"

if [[ ! "${DB_NAME}" =~ ^[a-zA-Z0-9_]{1,64}$ ]]; then
    echo "[ERROR] Invalid database name '${DB_NAME}' (allowed: letters, digits, underscore, max 64)." >&2
    exit 1
fi
if [[ ! "${DB_USER}" =~ ^[a-zA-Z0-9_]{1,32}$ ]]; then
    echo "[ERROR] Invalid database user '${DB_USER}' (allowed: letters, digits, underscore, max 32)." >&2
    exit 1
fi

if [[ -z "${DB_PASS}" ]]; then
    DB_PASS="$(python3 -c 'import secrets, string; alphabet=string.ascii_letters+string.digits; print("".join(secrets.choice(alphabet) for _ in range(28)))')"
fi

if [[ ! -f "${ENV_FILE}" ]]; then
    echo "[ERROR] Missing ${ENV_FILE}. Create it from .env.example first." >&2
    exit 1
fi

ROOT_PASS="$(grep -E '^MARIADB_ROOT_PASSWORD=' "${ENV_FILE}" | tail -n 1 | cut -d= -f2-)"
if [[ -z "${ROOT_PASS}" ]]; then
    echo "[ERROR] MARIADB_ROOT_PASSWORD is empty in ${ENV_FILE}." >&2
    exit 1
fi

# Escape single quotes in user password for SQL literal safety
SQL_PASS="${DB_PASS//\'/\'\'}"

docker exec -i -e "MYSQL_PWD=${ROOT_PASS}" "${CONTAINER_NAME}" mariadb -u root <<SQL
CREATE DATABASE IF NOT EXISTS \`${DB_NAME}\`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS '${DB_USER}'@'%' IDENTIFIED BY '${SQL_PASS}';
ALTER USER '${DB_USER}'@'%' IDENTIFIED BY '${SQL_PASS}';
GRANT ALL PRIVILEGES ON \`${DB_NAME}\`.* TO '${DB_USER}'@'%';
FLUSH PRIVILEGES;
SQL

echo "[OK] Database '${DB_NAME}' and user '${DB_USER}' are ready (scoped exclusively to '${DB_NAME}')."
if [[ "$#" -eq 2 ]]; then
    echo "[INFO] Generated password (store in project's .env, never in Git): ${DB_PASS}"
fi
