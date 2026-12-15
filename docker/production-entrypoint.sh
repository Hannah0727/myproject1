#!/bin/sh
set -eu

mkdir -p /var/app/static /var/app/private-exports /var/app/init
chown -R app:app /var/app 2>/dev/null || true

exec runuser -u app -- "$@"
