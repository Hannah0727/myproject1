#!/bin/sh
set -eu

source_db=/import-source/db.sqlite3
fixture=/var/app/init/sqlite-import.json
backup=/var/app/backups/pre-import-$(date +%Y%m%dT%H%M%SZ).dump

test -r "$source_db" || { echo "SQLite source is missing or unreadable." >&2; exit 1; }
mkdir -p /var/app/backups /var/app/init

export PGPASSWORD="$POSTGRES_PASSWORD"
pg_dump --host=postgres --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --format=custom --file="$backup"

if psql --host=postgres --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --tuples-only --no-align --command "SELECT EXISTS (SELECT 1 FROM auth_user UNION ALL SELECT 1 FROM chillme_event);" | grep -qx t; then
  echo "Target PostgreSQL already contains application data; import refused." >&2
  exit 1
fi

DJANGO_SETTINGS_MODULE=config.settings.dev SQLITE_DATABASE_PATH="$source_db" python manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.permission --exclude sessions > "$fixture"
python manage.py loaddata "$fixture"
python manage.py shell -c "from django.contrib.sites.models import Site; from allauth.socialaccount.models import SocialApp; print(f'Sites={Site.objects.count()} GoogleSocialApps={SocialApp.objects.filter(provider=\"google\").count()}')"
