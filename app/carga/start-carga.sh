#!/bin/sh
set -eu

URL="http://loja.cafeplanalto.lab/health"

echo "Aguardando disponibilidade da loja..."

until curl -fsS \
    --connect-timeout 2 \
    --max-time 5 \
    "$URL" > /dev/null 2>&1; do

    echo "Loja ainda indisponivel. Nova tentativa em 3 segundos..."
    sleep 3
done

echo "Loja disponivel. Iniciando gerador de carga da filial..."

while true; do
    echo "Iniciando ciclo de carga k6"

    k6 run --quiet /opt/carga/carga.js || \
        echo "Ciclo encerrado com erro"

    sleep 1
done
