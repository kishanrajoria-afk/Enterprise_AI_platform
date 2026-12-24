#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: postgres-backup.sh <output-file>" >&2
  exit 2
fi

: "${PGDATABASE:?Set PGDATABASE to the source database}"

umask 077
backup_tmp="$(mktemp "$1.tmp.XXXXXX")"
trap 'rm -f "$backup_tmp"' EXIT
pg_dump --format=custom --no-owner --no-privileges --file="$backup_tmp" --dbname="$PGDATABASE"
mv "$backup_tmp" "$1"
