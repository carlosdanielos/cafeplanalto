FROM grafana/k6:1.0.0 AS k6

FROM cafeplanalto/rede:0.1

ENV DATA_IP=172.20.20.20

COPY --from=k6 /usr/bin/k6 /usr/local/bin/k6

COPY carga/carga.js /opt/carga/carga.js
COPY carga/start-carga.sh /usr/local/bin/start-carga
COPY common/aguardar-eth1.sh /usr/local/bin/aguardar-eth1

RUN chmod +x \
    /usr/local/bin/start-carga \
    /usr/local/bin/aguardar-eth1

ENTRYPOINT ["/usr/local/bin/aguardar-eth1"]

CMD ["/usr/local/bin/start-carga"]
