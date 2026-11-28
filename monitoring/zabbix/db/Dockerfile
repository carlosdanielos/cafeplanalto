FROM postgres:16-alpine

RUN apk add --no-cache \
    iproute2 \
    iputils \
    bind-tools \
    curl

ENV DATA_IP=172.20.99.12

COPY app/common/aguardar-eth1.sh /usr/local/bin/aguardar-eth1

RUN chmod +x /usr/local/bin/aguardar-eth1

ENTRYPOINT ["/usr/local/bin/aguardar-eth1"]

CMD ["docker-entrypoint.sh", "postgres", "-c", "listen_addresses=172.20.99.12", "-c", "shared_buffers=128MB"]
