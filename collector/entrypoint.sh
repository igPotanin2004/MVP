#!/usr/bin/env bash
set -euo pipefail

cd /app

poetry run alembic -c migrations/alembic.ini upgrade head
exec poetry run python -m collector
