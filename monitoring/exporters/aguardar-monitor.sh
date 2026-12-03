#!/bin/sh
set -eu

until ip -4 -o addr show dev eth1 2>/dev/null | grep -Fq " ${DATA_IP}/24 "; do
    sleep 1
done

exec "$@"
