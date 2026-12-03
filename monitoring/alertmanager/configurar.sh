#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
umask 077

mkdir -p state/alertmanager-secret

read -rsp "Token do Telegram: " TOKEN
printf '\n'
read -rsp "Chat ID: " CHAT_ID
printf '\n'

[[ "$TOKEN" =~ ^[0-9]+:[A-Za-z0-9_-]{20,}$ ]] || exit 1
[[ "$CHAT_ID" =~ ^-?[0-9]+$ ]] || exit 1

printf '%s' "$TOKEN" > state/alertmanager-secret/telegram.token

sed "s/CHAT_ID_PLACEHOLDER/$CHAT_ID/" \
    monitoring/alertmanager/alertmanager.yml.example \
    > state/alertmanager-secret/alertmanager.yml

unset TOKEN CHAT_ID
echo "Configuracao local criada."
