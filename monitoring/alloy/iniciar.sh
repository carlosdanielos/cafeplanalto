#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/../.."

MOUNTS=()

for no in api web db dns cliente-carga; do
    LOG=$(docker inspect \
        --format '{{.LogPath}}' \
        "clab-cafeplanalto-$no")

    if [[ "$LOG" != *-json.log ]]; then
        echo "Log JSON indisponivel: $no"
        exit 1
    fi

    MOUNTS+=(
        -v "$(dirname "$LOG"):/logs/$no:ro"
    )
done

docker rm -f cafeplanalto-alloy >/dev/null 2>&1 || true

mkdir -p state/alloy

docker run -d \
    --name cafeplanalto-alloy \
    --user 0:0 \
    --network container:clab-cafeplanalto-prometheus \
    "${MOUNTS[@]}" \
    -v "$PWD/monitoring/alloy/config.alloy:/etc/alloy/config.alloy:ro" \
    -v "$PWD/state/alloy:/var/lib/alloy" \
    grafana/alloy:v1.9.1 \
    run \
    --storage.path=/var/lib/alloy \
    --server.http.listen-addr=172.20.99.20:12345 \
    /etc/alloy/config.alloy
