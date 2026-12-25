#!/bin/sh
# Copy the hub SQLite database to the archive backup directory.
set -eu
SRC="${MEMCONST_HUB_DB:-$HOME/.local/share/memconst/hub.sqlite3}"
DEST_DIR="/mnt/archive/backups/memconst"
STAMP=$(date +%Y%m%d-%H%M%S)
mkdir -p "$DEST_DIR"
if [ ! -f "$SRC" ]; then
  echo "hub db missing: $SRC" >&2
  exit 1
fi
python3 - "$SRC" "$DEST_DIR/hub-$STAMP.sqlite3" <<'PY'
import sqlite3
import sys
src, dest = sys.argv[1], sys.argv[2]
src_conn = sqlite3.connect(src)
dst_conn = sqlite3.connect(dest)
src_conn.backup(dst_conn)
dst_conn.close()
src_conn.close()
print(dest)
PY
