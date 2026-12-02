#!/bin/sh
set -e

# Bring the schema up to date before serving traffic.
if [ "${REPOSITORY_BACKEND:-sqlalchemy}" = "sqlalchemy" ]; then
    alembic upgrade head
fi

exec "$@"
