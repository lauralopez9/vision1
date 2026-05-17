#!/bin/sh
set -e

cd /app/proyecto_web

mkdir -p data uploads history_media/in history_media/out

if [ -f /app/proyecto_web/.env ]; then
  set -a
  # shellcheck disable=SC1091
  . /app/proyecto_web/.env
  set +a
fi

if [ "${AGRISCAN_DB}" = "mysql" ] || [ "${AGRISCAN_DB}" = "auto" ]; then
  host="${MYSQL_HOST:-mysql}"
  port="${MYSQL_PORT:-3306}"
  echo "Esperando MySQL en ${host}:${port}..."
  i=0
  while [ "$i" -lt 60 ]; do
    if python -c "import socket; s=socket.socket(); s.settimeout(2); s.connect(('${host}', int('${port}'))); s.close()" 2>/dev/null; then
      echo "MySQL disponible."
      break
    fi
    i=$((i + 1))
    sleep 2
  done
fi

exec "$@"
