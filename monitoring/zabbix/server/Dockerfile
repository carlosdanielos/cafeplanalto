FROM zabbix/zabbix-server-pgsql:alpine-8.0-latest

USER root

RUN apk add --no-cache \
    iproute2 \
    bind-tools \
    curl \
    su-exec \
    net-snmp-tools

ENV DATA_IP=172.20.99.10

COPY app/common/aguardar-eth1.sh /usr/local/bin/aguardar-eth1

RUN chmod +x /usr/local/bin/aguardar-eth1

ENTRYPOINT ["/usr/local/bin/aguardar-eth1", "/sbin/su-exec", "zabbix", "/usr/bin/docker-entrypoint"]

CMD ["/usr/sbin/zabbix_server", "--foreground", "-c", "/etc/zabbix/zabbix_server.conf"]
