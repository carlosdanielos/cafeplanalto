#!/bin/bash
set -euo pipefail

docker rm -f cafeplanalto-cadvisor >/dev/null 2>&1 || true

docker run -d \
    --name cafeplanalto-cadvisor \
    --network container:clab-cafeplanalto-prometheus \
    --cgroupns=host \
    --privileged \
    --volume /:/rootfs:ro \
    --volume /var/run:/var/run:ro \
    --volume /sys:/sys:ro \
    --volume /var/lib/docker:/var/lib/docker:ro \
    ghcr.io/google/cadvisor:v0.61.1 \
    --listen_ip=172.20.99.20 \
    --port=8080 \
    --docker_only=true \
    --store_container_labels=false \
    --housekeeping_interval=10s
