#!/bin/sh
set -eu

echo "Aguardando configuracao da interface eth1..."

until ip -4 addr show dev eth1 2>/dev/null | grep -q '172.20.10.10/24'; do
    sleep 1
done

echo "Interface configurada. Iniciando CoreDNS..."

exec /usr/local/bin/coredns -conf /etc/coredns/Corefile
