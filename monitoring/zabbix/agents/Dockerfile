ARG BASE
FROM ${BASE}

USER root

ARG WITH_PG=0

RUN set -eux; \
    if command -v apk >/dev/null; then \
        apk add --no-cache zabbix-agent2; \
        if [ "$WITH_PG" = "1" ]; then \
            apk add --no-cache zabbix-agent2-plugin-postgresql; \
        fi; \
    elif command -v apt-get >/dev/null; then \
        apt-get update; \
        apt-get install -y --no-install-recommends zabbix-agent2; \
        rm -rf /var/lib/apt/lists/*; \
    else \
        echo "Distribuicao Linux nao suportada"; \
        exit 1; \
    fi

COPY start-agent.sh /usr/local/bin/start-agent
COPY pg-monitor.sql /tmp/pg-monitor.sql

RUN chmod +x /usr/local/bin/start-agent && \
    if [ "$WITH_PG" = "1" ]; then \
        cp /tmp/pg-monitor.sql \
            /docker-entrypoint-initdb.d/02-monitor.sql; \
    fi && \
    rm /tmp/pg-monitor.sql
