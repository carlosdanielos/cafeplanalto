#!/bin/sh
set -eu

echo "Aguardando endereco ${DATA_IP} na interface eth1..."

until ip -4 -o addr show dev eth1 2>/dev/null |
    grep -Fq " ${DATA_IP}/24 "; do
    sleep 1
done

echo "Interface eth1 configurada. Iniciando servico..."

exec "$@"
