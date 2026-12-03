#!/bin/sh
set -eu

HOST="${1:?Informe o hostname}"
DATA_IP="${2:?Informe o IP de dados}"

CONF=/etc/zabbix/cafeplanalto.conf

cat > "$CONF" <<CONFIG
Hostname=${HOST}
Server=172.20.99.10
ListenIP=${DATA_IP}
ListenPort=10050
LogType=console
PidFile=/tmp/cafeplanalto-agent2.pid
Timeout=5
CONFIG

if [ "$HOST" = "db" ]; then
    PLUGIN=$(find /etc/zabbix -type f \
        -name postgresql.conf | head -n 1)

    if [ -z "$PLUGIN" ]; then
        echo "Configuracao do plugin PostgreSQL ausente"
        exit 1
    fi

    printf 'Include=%s\n' "$PLUGIN" >> "$CONF"
fi

chmod 644 "$CONF"

AGENT=$(command -v zabbix_agent2)

nohup su -s /bin/sh zabbix \
    -c "exec $AGENT -c $CONF" \
    </dev/null >/tmp/zabbix-agent2.log 2>&1 &

for tentativa in $(seq 1 30); do
    if ss -lnt | grep -Fq "${DATA_IP}:10050"; then
        break
    fi
    sleep 1
done

if ! ss -lnt | grep -Fq "${DATA_IP}:10050"; then
    cat /tmp/zabbix-agent2.log
    exit 1
fi

echo "Agent 2 iniciado em ${DATA_IP}:10050"

nohup /usr/local/bin/node_exporter \
    --web.listen-address="${DATA_IP}:9100" \
    --collector.disable-defaults \
    --collector.cpu \
    --collector.meminfo \
    --collector.filesystem \
    --collector.diskstats \
    --collector.loadavg \
    --collector.netdev \
    </dev/null >/tmp/node-exporter.log 2>&1 &

case "$HOST" in
    web)
        nohup /usr/local/bin/nginx-prometheus-exporter \
            --web.listen-address="${DATA_IP}:9113" \
            --nginx.scrape-uri="http://${DATA_IP}/nginx_status" \
            </dev/null >/tmp/nginx-exporter.log 2>&1 &
        ;;
    db)
        DATA_SOURCE_NAME="postgresql://prom_monitor:lab-prom-only@${DATA_IP}:5432/cafeplanalto?sslmode=disable" \
        nohup /usr/local/bin/postgres_exporter \
            --web.listen-address="${DATA_IP}:9187" \
            </dev/null >/tmp/postgres-exporter.log 2>&1 &
        ;;
esac
