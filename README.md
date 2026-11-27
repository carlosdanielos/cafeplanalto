# Cafe Planalto

Trabalho pratico da disciplina de Projeto e Administracao
de Redes - Sistemas de Informacao - IFBA.

## Objetivo

Construir uma infraestrutura virtual com matriz, filial
e enlace WAN, monitorada por Zabbix e Prometheus + Grafana.

## Requisitos

- Ubuntu Server 24.04 LTS
- Docker Engine
- Containerlab
- Git
- Make

## Implantacao

    make up

## Inspecao

    make inspect

## Remocao do laboratorio

    make down

## Simulacao de falhas

Derrubar o enlace WAN:

    make wan-down

Recuperar o enlace WAN:

    make wan-up

A recuperacao tambem restaura as rotas estaticas
associadas ao enlace WAN.

## Redes

- WAN: 10.0.0.0/30
- LAN Servicos: 172.20.10.0/24
- LAN Gerencia: 172.20.99.0/24
- LAN Filial: 172.20.20.0/24
- Gerencia fora de banda: 172.30.0.0/24

O trafego de monitoramento deve utilizar a rede de dados,
e nao as interfaces eth0 de gerencia fora de banda.

## Estado atual

Infraestrutura inicial com dois roteadores, tres switches,
roteamento estatico e tres hosts de teste com CoreDNS já instalado.

## DNS interno

Servidor CoreDNS: 172.20.10.10
Zona: cafeplanalto.lab
Loja: loja.cafeplanalto.lab

Teste a partir da filial:

    docker exec clab-cafeplanalto-cliente-carga dig loja.cafeplanalto.lab

Os registros DNS ficam em network/dns/db.cafeplanalto.lab.

O servidor DNS atende pela rede de dados, na LAN Servicos.

## Aplicacao da loja

A loja utiliza tres camadas:

- Nginx: 172.20.10.20:80
- FastAPI: 172.20.10.21:8000
- PostgreSQL: 172.20.10.22:5432

Endereco: http://loja.cafeplanalto.lab

Endpoints implementados:

- GET /produtos
- POST /pedidos
- GET /health
- GET /nginx_status (Nginx)

Teste da aplicacao a partir da filial:

    docker exec clab-cafeplanalto-cliente-carga curl http://loja.cafeplanalto.lab/health

Consulta do catalogo:

    docker exec clab-cafeplanalto-cliente-carga curl http://loja.cafeplanalto.lab/produtos

Consulta dos pedidos no banco:

    docker exec clab-cafeplanalto-db psql -U cafe_admin -d cafeplanalto -c "SELECT * FROM pedidos;"

A aplicacao utiliza um pool de conexoes com o banco.

As credenciais presentes nesta versao sao ficticias,
descartaveis e exclusivas do laboratorio isolado.

Os dados de pedidos nao possuem persistencia permanente
garantida apos a destruicao do laboratorio.

As metricas, os logs estruturados, a injecao de falhas
e o gerador de carga serao implementados na proxima etapa.
