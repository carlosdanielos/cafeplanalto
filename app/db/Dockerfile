FROM postgres:16-alpine

RUN apk add --no-cache \
    iproute2 iputils bind-tools traceroute curl

ENV DATA_IP=172.20.10.22

COPY db/init.sql /docker-entrypoint-initdb.d/01-init.sql
COPY common/aguardar-eth1.sh /usr/local/bin/aguardar-eth1

RUN chmod +x /usr/local/bin/aguardar-eth1

ENTRYPOINT ["/usr/local/bin/aguardar-eth1"]

CMD ["docker-entrypoint.sh", "postgres", "-c", "listen_addresses=172.20.10.22"]
