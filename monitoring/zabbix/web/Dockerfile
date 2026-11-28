FROM zabbix/zabbix-web-nginx-pgsql:alpine-8.0-latest

USER root

RUN apk add --no-cache \
    iproute2 \
    iputils \
    bind-tools \
    postgresql-client \
    su-exec

ENV DATA_IP=172.20.99.11

COPY app/common/aguardar-eth1.sh /usr/local/bin/aguardar-eth1
COPY monitoring/zabbix/web/start-web.sh /usr/local/bin/start-web

RUN chmod +x \
    /usr/local/bin/aguardar-eth1 \
    /usr/local/bin/start-web

ENTRYPOINT ["/usr/local/bin/aguardar-eth1"]

CMD ["/usr/local/bin/start-web"]
