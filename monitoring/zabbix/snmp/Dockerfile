FROM cafeplanalto/rede:0.1

RUN apk add --no-cache \
    net-snmp \
    net-snmp-tools \
    iproute2-tc

COPY r-matriz.conf /etc/snmp/r-matriz.conf
COPY r-filial.conf /etc/snmp/r-filial.conf
