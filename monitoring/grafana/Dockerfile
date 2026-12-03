FROM grafana/grafana:12.0.2

USER root

RUN apk add --no-cache iproute2 su-exec curl

COPY exporters/aguardar-monitor.sh /usr/local/bin/aguardar-monitor
COPY grafana/iniciar.sh /usr/local/bin/iniciar-grafana

RUN chmod +x /usr/local/bin/aguardar-monitor \
    /usr/local/bin/iniciar-grafana

ENTRYPOINT ["/usr/local/bin/aguardar-monitor"]
CMD ["/usr/local/bin/iniciar-grafana"]
