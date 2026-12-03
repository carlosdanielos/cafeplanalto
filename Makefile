.RECIPEPREFIX := >

TOPOLOGY := cafeplanalto.clab.yml
BRIDGES := sw-servicos sw-gerencia sw-filial

.PHONY: up down build bridges inspect

build:
>docker build -t cafeplanalto/rede:0.1 network/roteador
>docker build -t cafeplanalto/dns:0.1 network/dns
>docker build -t cafeplanalto/db:0.1 -f app/db/Dockerfile app
>docker build -t cafeplanalto/api:0.1 -f app/api/Dockerfile app
>docker build -t cafeplanalto/web:0.1 -f app/web/Dockerfile app
>docker build -t cafeplanalto/carga:0.1 -f app/carga/Dockerfile app
>docker build -t cafeplanalto/zabbix-db:0.1 -f monitoring/zabbix/db/Dockerfile .
>docker build -t cafeplanalto/zabbix-server:0.1 -f monitoring/zabbix/server/Dockerfile .
>docker build -t cafeplanalto/zabbix-web:0.1 -f monitoring/zabbix/web/Dockerfile .
>docker build -t cafeplanalto/roteador:0.2 monitoring/zabbix/snmp
>docker build --build-arg BASE=cafeplanalto/dns:0.1 -t cafeplanalto/dns:0.2 monitoring/zabbix/agents
>docker build --build-arg BASE=cafeplanalto/web:0.1 -t cafeplanalto/web:0.2 monitoring/zabbix/agents
>docker build --build-arg BASE=cafeplanalto/api:0.1 -t cafeplanalto/api:0.2 monitoring/zabbix/agents
>docker build --build-arg BASE=cafeplanalto/db:0.1 --build-arg WITH_PG=1 -t cafeplanalto/db:0.2 monitoring/zabbix/agents
>docker build -t cafeplanalto/monitor:0.1 monitoring/exporters
>docker build -t cafeplanalto/grafana:0.1 -f monitoring/grafana/Dockerfile monitoring
>docker build -t cafeplanalto/loki:0.1 -f monitoring/loki/Dockerfile monitoring

bridges:
>@for br in $(BRIDGES); do \
>    ip link show "$$br" >/dev/null 2>&1 || sudo ip link add name "$$br" type bridge || exit 1; \
>    sudo ip link set dev "$$br" up || exit 1; \
>done

up: build bridges
>mkdir -p state/zabbix-db state/prometheus state/alertmanager state/grafana state/loki state/alloy
>test -s state/alertmanager-secret/alertmanager.yml || bash monitoring/alertmanager/configurar.sh
>sudo containerlab deploy -t $(TOPOLOGY)
>$(MAKE) cadvisor-up
>$(MAKE) alloy-up

down:
>docker rm -f cafeplanalto-alloy >/dev/null 2>&1 || true
>docker rm -f cafeplanalto-cadvisor >/dev/null 2>&1 || true
>sudo containerlab destroy -t $(TOPOLOGY) --cleanup
>@for br in $(BRIDGES); do \
>    if ip link show "$$br" >/dev/null 2>&1; then \
>        sudo ip link delete "$$br" type bridge || exit 1; \
>    fi; \
>done

inspect:
>sudo containerlab inspect -t $(TOPOLOGY)

.PHONY: wan-down wan-up

wan-down:
>docker exec clab-cafeplanalto-r-filial ip link set eth1 down

wan-up:
>docker exec clab-cafeplanalto-r-filial ip link set eth1 up
>docker exec clab-cafeplanalto-r-filial ip route replace 172.20.10.0/24 via 10.0.0.1 dev eth1
>docker exec clab-cafeplanalto-r-filial ip route replace 172.20.99.0/24 via 10.0.0.1 dev eth1
>docker exec clab-cafeplanalto-r-matriz ip route replace 172.20.20.0/24 via 10.0.0.2 dev eth1

.PHONY: caos-latencia caos-erros caos-reset

caos-latencia:
>docker exec clab-cafeplanalto-api curl -sS -f -X POST http://172.20.10.21:8000/admin/caos -H 'Content-Type: application/json' -d '{"latencia_ms":800,"taxa_erro":0}'

caos-erros:
>docker exec clab-cafeplanalto-api curl -sS -f -X POST http://172.20.10.21:8000/admin/caos -H 'Content-Type: application/json' -d '{"latencia_ms":0,"taxa_erro":0.2}'

caos-reset:
>docker exec clab-cafeplanalto-api curl -sS -f -X POST http://172.20.10.21:8000/admin/caos -H 'Content-Type: application/json' -d '{"latencia_ms":0,"taxa_erro":0}'

.PHONY: zabbix-hosts
zabbix-hosts:
>python3 monitoring/zabbix/provisionamento/hosts.py

.PHONY: zabbix-alertas

zabbix-alertas:
>python3 monitoring/zabbix/provisionamento/alertas.py

.PHONY: zabbix-visualizacao
zabbix-visualizacao:
>python3 monitoring/zabbix/provisionamento/visualizacao.py

.PHONY: zabbix-visualizacao-check
zabbix-visualizacao-check:
>python3 monitoring/zabbix/provisionamento/visualizacao.py --verificar

.PHONY: zabbix-retencao
zabbix-retencao:
>python3 monitoring/zabbix/provisionamento/retencao.py

.PHONY: zabbix-retencao-check
zabbix-retencao-check:
>python3 monitoring/zabbix/provisionamento/retencao.py --verificar

.PHONY: zabbix-notificacoes
zabbix-notificacoes:
>python3 monitoring/zabbix/provisionamento/notificacoes.py

.PHONY: zabbix-notificacoes-check
zabbix-notificacoes-check:
>python3 monitoring/zabbix/provisionamento/notificacoes.py --verificar

.PHONY: zabbix-provisionar
zabbix-provisionar:
>$(MAKE) zabbix-hosts
>$(MAKE) zabbix-alertas
>$(MAKE) zabbix-visualizacao
>$(MAKE) zabbix-retencao
>$(MAKE) zabbix-notificacoes

.PHONY: zabbix-check
zabbix-check:
>$(MAKE) zabbix-visualizacao-check
>$(MAKE) zabbix-retencao-check
>$(MAKE) zabbix-notificacoes-check

.PHONY: cadvisor-up
cadvisor-up:
>bash monitoring/exporters/cadvisor.sh

.PHONY: alloy-up
alloy-up:
>bash monitoring/alloy/iniciar.sh

.PHONY: rota-down rota-up wan-degradar wan-normal db-down db-up dns-down dns-up

rota-down:
>docker exec clab-cafeplanalto-r-matriz ip route del 172.20.20.0/24 via 10.0.0.2

rota-up:
>docker exec clab-cafeplanalto-r-matriz ip route replace 172.20.20.0/24 via 10.0.0.2 dev eth1

wan-degradar:
>docker exec clab-cafeplanalto-r-filial tc qdisc replace dev eth1 root netem delay 300ms loss 5%

wan-normal:
>docker exec clab-cafeplanalto-r-filial tc qdisc del dev eth1 root

db-down:
>docker stop clab-cafeplanalto-db

db-up:
>bash scripts/recuperar-servicos.sh db

dns-down:
>docker stop clab-cafeplanalto-dns

dns-up:
>bash scripts/recuperar-servicos.sh dns

.PHONY: setup
setup:
>$(MAKE) up
>timeout 180 sh -c 'until curl -fsS http://127.0.0.1:8081/api_jsonrpc.php -H "Content-Type: application/json" -d "{\"jsonrpc\":\"2.0\",\"method\":\"apiinfo.version\",\"params\":{},\"id\":1}" | jq -e ".result | type == \"string\"" >/dev/null; do sleep 3; done'
>$(MAKE) zabbix-provisionar

.PHONY: servicos-up

servicos-up:
>bash scripts/recuperar-servicos.sh dns db
