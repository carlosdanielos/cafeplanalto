FROM nginx:1.28-alpine

RUN apk add --no-cache \
    iproute2 iputils bind-tools traceroute curl

ENV DATA_IP=172.20.10.20

COPY web/default.conf /etc/nginx/conf.d/default.conf
COPY web/index.html /usr/share/nginx/html/index.html
COPY common/aguardar-eth1.sh /usr/local/bin/aguardar-eth1

RUN chmod +x /usr/local/bin/aguardar-eth1

EXPOSE 80

ENTRYPOINT ["/usr/local/bin/aguardar-eth1"]

CMD ["nginx", "-g", "daemon off;"]
