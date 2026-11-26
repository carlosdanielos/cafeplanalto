FROM coredns/coredns:1.15.0 AS coredns

FROM cafeplanalto/rede:0.1

COPY --from=coredns /coredns /usr/local/bin/coredns

COPY Corefile /etc/coredns/Corefile
COPY db.cafeplanalto.lab /etc/coredns/db.cafeplanalto.lab
COPY start-dns.sh /usr/local/bin/start-dns.sh

RUN chmod +x /usr/local/bin/start-dns.sh

EXPOSE 53/udp 53/tcp

CMD ["/usr/local/bin/start-dns.sh"]
