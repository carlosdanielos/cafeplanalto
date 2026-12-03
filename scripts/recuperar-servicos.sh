#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ "$#" -eq 0 ]; then
    exit 1
fi

# Iniciar os containers solicitados.
for no in "$@"; do
    case "$no" in
        dns|db) ;;
        *) echo "No invalido: $no"; exit 1 ;;
    esac

    c="clab-cafeplanalto-$no"

    case "$(docker inspect -f '{{.State.Status}}' "$c")" in
        exited) docker start "$c" ;;
        paused) docker unpause "$c" ;;
        running) ;;
        *) echo "Estado inesperado: $c"; exit 1 ;;
    esac
done

# Identificar enlaces ausentes.
reparar=0

for no in "$@"; do
    if ! docker exec "clab-cafeplanalto-$no" \
        ip link show eth1 >/dev/null 2>&1; then
        reparar=1
    fi
done

if [ "$reparar" -eq 1 ]; then
    sudo containerlab deploy -t cafeplanalto.clab.yml --dry-run

    read -rp "O plano apenas recupera os enlaces esperados? [s/N] " resp
    [[ "$resp" == "s" || "$resp" == "S" ]] || exit 1

    sudo containerlab deploy -t cafeplanalto.clab.yml
fi

# Restaurar enderecamento, rotas e monitoramento.
for no in "$@"; do
    c="clab-cafeplanalto-$no"

    case "$no" in
        dns) ip=172.20.10.10; ports=(10050 9100) ;;
        db)  ip=172.20.10.22; ports=(10050 9100 9187) ;;
    esac

    docker exec "$c" ip link set eth1 up
    docker exec "$c" ip addr replace "$ip/24" dev eth1
    docker exec "$c" ip route replace 172.20.0.0/16 via 172.20.10.1 dev eth1
    docker exec "$c" ip route replace 10.0.0.0/30 via 172.20.10.1 dev eth1

    missing=0
    for port in "${ports[@]}"; do
        if ! docker exec "$c" ss -lnt | grep -Fq "$ip:$port"; then
            missing=$((missing + 1))
        fi
    done

    if [ "$missing" -eq "${#ports[@]}" ]; then
        docker exec "$c" /usr/local/bin/start-agent "$no" "$ip"
    elif [ "$missing" -ne 0 ]; then
        echo "Monitoramento parcialmente ativo em $no. Verifique as portas."
        exit 1
    fi

    docker exec "$c" ip -4 -br addr
    docker exec "$c" ss -lntup
    echo "Configuracao restaurada: $no"
done
