#!/bin/sh
# Container start command: apply database migrations, then start the API.
set -e

echo "Applying database migrations..."
alembic upgrade head

# --proxy-headers: trust X-Forwarded-* only from the IPs listed in the
# FORWARDED_ALLOW_IPS environment variable. Settings validation rejects a
# missing production proxy list; Uvicorn reads this same environment variable.
echo "Starting API server on port ${PORT:-8000}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers
