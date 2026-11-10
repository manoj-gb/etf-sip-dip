#!/bin/sh
set -e
if [ "${STORAGE:-postgres}" = "postgres" ]; then
  alembic upgrade head
fi
exec "$@"
