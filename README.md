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
