FROM cafeplanalto/rede:0.1

COPY --from=grafana/loki:3.5.1 /usr/bin/loki /usr/local/bin/loki
COPY exporters/aguardar-monitor.sh /usr/local/bin/aguardar-monitor

RUN chmod +x /usr/local/bin/aguardar-monitor

ENTRYPOINT ["/usr/local/bin/aguardar-monitor"]
