#!/bin/sh
# Wait for MySQL, apply migrations, collect static files, optionally seed demo data.
set -e
echo "Waiting for MySQL at ${MYSQL_HOST}:${MYSQL_PORT}..."
python - <<'PY'
import os, time, MySQLdb
for attempt in range(60):
    try:
        MySQLdb.connect(host=os.environ["MYSQL_HOST"], port=int(os.environ.get("MYSQL_PORT", 3306)),
                        user=os.environ["MYSQL_USER"], passwd=os.environ["MYSQL_PASSWORD"]).close()
        break
    except MySQLdb.OperationalError:
        time.sleep(2)
else:
    raise SystemExit("MySQL did not become available")
PY
python manage.py migrate --noinput
python manage.py collectstatic --noinput >/dev/null
if [ "${SEED_ON_START:-false}" = "true" ]; then
    python manage.py seed_data
fi
exec "$@"
