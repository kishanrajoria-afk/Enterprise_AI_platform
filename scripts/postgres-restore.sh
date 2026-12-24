#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: postgres-restore.sh <backup-file>" >&2
  exit 2
fi

: "${RESTORE_TARGET_DATABASE:?Set RESTORE_TARGET_DATABASE to an existing, empty database}"
if [[ "${PGDATABASE:-}" == "$RESTORE_TARGET_DATABASE" ]]; then
  echo "Refusing to restore into the source PGDATABASE" >&2
  exit 1
fi
if [[ ! -s "$1" ]]; then
  echo "Backup file is missing or empty: $1" >&2
  exit 1
fi

pg_restore \
  --exit-on-error \
  --single-transaction \
  --no-owner \
  --no-privileges \
  --dbname="$RESTORE_TARGET_DATABASE" \
  "$1"
