set -e

# Only when there are migrations waiting: dump the database first, and stop if the dump fails.
if ! python manage.py migrate --check > /dev/null 2>&1; then
    echo "Migrations pending: backing up the database"
    umask 077                                       # dumps hold user data, so owner-only
    mkdir -p /backups
    BACKUP="/backups/db-$(date +%Y%m%d-%H%M%S).dump"
    PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -Fc -h "${POSTGRES_HOST:-db}" -p "${POSTGRES_PORT:-5432}" \
        -U "$POSTGRES_USER" -f "$BACKUP.partial" "$POSTGRES_DB" || { rm -f "$BACKUP.partial"; echo "Backup failed: not migrating"; exit 1; }
    mv "$BACKUP.partial" "$BACKUP"                  # only a finished dump gets the real name
    echo "Backup saved to $BACKUP"
    ls -1t /backups/db-*.dump | tail -n +6 | xargs -r rm --     # keep the newest 5
fi

echo "Migrating to DB"
python manage.py migrate --noinput

echo "Starting server"
exec gunicorn mandarin_proj.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2
