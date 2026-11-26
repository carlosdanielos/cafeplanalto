.RECIPEPREFIX := >

TOPOLOGY := cafeplanalto.clab.yml
BRIDGES := sw-servicos sw-gerencia sw-filial

.PHONY: up down build bridges inspect

build:
>docker build -t cafeplanalto/rede:0.1 network/roteador
>docker build -t cafeplanalto/dns:0.1 network/dns

bridges:
>@for br in $(BRIDGES); do \
>    ip link show "$$br" >/dev/null 2>&1 || sudo ip link add name "$$br" type bridge || exit 1; \
>    sudo ip link set dev "$$br" up || exit 1; \
>done

up: build bridges
>sudo containerlab deploy -t $(TOPOLOGY)

down:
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
