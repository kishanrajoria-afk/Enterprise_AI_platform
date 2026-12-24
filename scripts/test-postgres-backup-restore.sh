#!/usr/bin/env bash
set -euo pipefail

: "${PGDATABASE:?Set PGDATABASE to the migrated source database}"

source_user_count="$(
  psql --no-psqlrc --tuples-only --no-align \
    --dbname="$PGDATABASE" \
    --command="SELECT COUNT(*) FROM users"
)"
backup_file="$(mktemp)"
restore_database="${BACKUP_RESTORE_DATABASE:-jkaiverse_restore_test_$$}"
restore_created=false

cleanup() {
  if [[ "$restore_created" == "true" ]]; then
    dropdb --if-exists "$restore_database"
  fi
  rm -f "$backup_file"
}
trap cleanup EXIT

bash "$(dirname "$0")/postgres-backup.sh" "$backup_file"
createdb "$restore_database"
restore_created=true
RESTORE_TARGET_DATABASE="$restore_database" \
  bash "$(dirname "$0")/postgres-restore.sh" "$backup_file"

migration_count="$(
  psql --no-psqlrc --tuples-only --no-align \
    --dbname="$restore_database" \
    --command="SELECT COUNT(*) FROM alembic_version"
)"
if [[ "$migration_count" -lt 1 ]]; then
  echo "Restored database is missing Alembic migration state" >&2
  exit 1
fi
restored_user_count="$(
  psql --no-psqlrc --tuples-only --no-align \
    --dbname="$restore_database" \
    --command="SELECT COUNT(*) FROM users"
)"
if [[ "$restored_user_count" != "$source_user_count" ]]; then
  echo "Restored user count does not match the backup source" >&2
  exit 1
fi

echo "PostgreSQL backup restored and validated in $restore_database"
