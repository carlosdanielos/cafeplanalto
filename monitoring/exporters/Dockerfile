FROM cafeplanalto/rede:0.1

COPY --from=prom/prometheus:v3.5.0 /bin/prometheus /usr/local/bin/prometheus
COPY --from=prom/prometheus:v3.5.0 /bin/promtool /usr/local/bin/promtool
COPY --from=prom/alertmanager:v0.28.1 /bin/alertmanager /usr/local/bin/alertmanager
COPY --from=prom/alertmanager:v0.28.1 /bin/amtool /usr/local/bin/amtool
COPY --from=prom/blackbox-exporter:v0.26.0 /bin/blackbox_exporter /usr/local/bin/blackbox_exporter

COPY aguardar-monitor.sh /usr/local/bin/aguardar-monitor

RUN chmod +x /usr/local/bin/aguardar-monitor

ENTRYPOINT ["/usr/local/bin/aguardar-monitor"]
