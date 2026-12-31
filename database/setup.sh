#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source .env
mysql=/opt/homebrew/opt/mysql@8.4/bin/mysql
root=("$mysql" --protocol=socket --socket=/tmp/mysql.sock -u root --batch --skip-column-names)
version_and_dir=$("${root[@]}" -e 'SELECT CONCAT(VERSION()," ",@@datadir);')
case "$version_and_dir" in
  8.4.*' /opt/homebrew/var/mysql/'*) ;; 
  *) echo 'Unexpected database server. Stopping without modifying any database.'; exit 1;;
esac
printf 'Confirmed native Homebrew server: %s\n' "$version_and_dir"
count=$("${root[@]}" -e "SELECT COUNT(*) FROM information_schema.tables WHERE TABLE_SCHEMA='AgriVest';")
if [ "$count" -eq 0 ]; then
  "${root[@]}" < database/schema.sql
else
  echo 'AgriVest already contains tables; checking schema names without importing again.'
fi
expected=$(sed -n 's/^CREATE TABLE `\([^`]*\)`.*/\1/p' database/schema.sql | tr '[:upper:]' '[:lower:]' | sort)
actual=$("${root[@]}" -e "SELECT TABLE_NAME FROM information_schema.tables WHERE TABLE_SCHEMA='AgriVest' AND TABLE_TYPE='BASE TABLE';" | tr '[:upper:]' '[:lower:]' | sort)
if [ "$expected" != "$actual" ]; then
  echo 'Schema differs from the expected 24 tables. No existing tables have been dropped. Please inspect the server before proceeding.'
  exit 1
fi
[[ "$DB_USER" == agrivest_app && "$DB_NAME" == AgriVest && "$DB_PASSWORD" =~ ^[0-9a-f]{48}$ ]] || { echo 'Unexpected local configuration.'; exit 1; }
"${root[@]}" <<SQL
CREATE USER IF NOT EXISTS 'agrivest_app'@'127.0.0.1' IDENTIFIED BY '${DB_PASSWORD}';
GRANT ALL PRIVILEGES ON AgriVest.* TO 'agrivest_app'@'127.0.0.1';
SQL
.venv/bin/python backend/manage.py check --database default
.venv/bin/python backend/manage.py shell -c "from django.db import connection; c=connection.cursor(); c.execute('SELECT VERSION(), DATABASE()'); print('Django connected:', c.fetchone()); print('Table count:', len(connection.introspection.table_names()))"
