#!/usr/bin/env bash
# Linux/macOS equivalent of setup_mysql.ps1. Prompts for the MySQL root password.
set -euo pipefail
cd "$(dirname "$0")/.."
APP_PASSWORD=$(grep '^MYSQL_PASSWORD=' .env | cut -d= -f2-)
sed "s/__APP_PASSWORD__/${APP_PASSWORD}/g" database/setup_mysql.sql | mysql -u root -p
echo "Database 'resume_screening' and user 'resume_app' are ready."
