#!/bin/sh
set -eu

GRUPO_ZABBIX="$(id -gn zabbix)"

echo "Preparando permissoes dos logs..."

mkdir -p /var/log/nginx
mkdir -p /var/log/zabbix-web

chown zabbix:"${GRUPO_ZABBIX}" \
    /var/log/nginx \
    /var/log/zabbix-web

chmod 750 \
    /var/log/nginx \
    /var/log/zabbix-web

for caminho in \
    /var/log/nginx/access.log \
    /var/log/nginx/error.log \
    /var/log/zabbix-web/frontend.log
do
    if [ -L "${caminho}" ]; then
        rm -f "${caminho}"
    fi

    touch "${caminho}"
    chown zabbix:"${GRUPO_ZABBIX}" "${caminho}"
    chmod 640 "${caminho}"
done

echo "Permissoes dos logs configuradas."

echo "Aguardando inicializacao do banco do Zabbix..."

export PGPASSWORD="${POSTGRES_PASSWORD}"

until psql \
    -h "${DB_SERVER_HOST}" \
    -U "${POSTGRES_USER}" \
    -d "${POSTGRES_DB}" \
    -tAc "SELECT COUNT(*) FROM users;" \
    2>/dev/null | grep -Eq '^[1-9][0-9]*$'
do
    sleep 3
done

unset PGPASSWORD

echo "Banco inicializado. Iniciando frontend..."
echo "Logs em /var/log/zabbix-web/frontend.log"

exec /sbin/su-exec zabbix \
    /usr/bin/docker-entrypoint \
    >> /var/log/zabbix-web/frontend.log 2>&1
