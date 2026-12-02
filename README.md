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

## Instrumentacao e observabilidade

A API expoe metricas no endpoint:

    http://172.20.10.21:8000/metrics

Metricas obrigatorias:

- http_requests_total
- http_request_duration_seconds
- pedidos_criados_total
- pedidos_valor_reais_total
- db_pool_conexoes_em_uso

Os logs das requisicoes sao registrados em JSON
na saida padrao da API.

## Injecao de falhas

Simular latencia de 800 ms:

    make caos-latencia

Simular taxa de erros HTTP 500 de 20%:

    make caos-erros

Desativar as falhas artificiais:

    make caos-reset

## Gerador de carga

O cliente-carga utiliza k6 na LAN Filial.

- Taxa programada: 10 requisicoes por segundo
- 80% de consultas ao catalogo
- 20% de criacao de pedidos
- Execucao continua em ciclos de 10 minutos
- Acesso pelo dominio loja.cafeplanalto.lab

O gerador inicia automaticamente com make up.

## Zabbix

Plataforma de monitoramento de rede e infraestrutura.

Versao: Zabbix 8.0 LTS.

Componentes:

- zabbix-server: 172.20.99.10:10051
- zabbix-web: 172.20.99.11:8080
- zabbix-db: 172.20.99.12:5432

O banco do Zabbix e independente do banco da loja.

Os dados persistentes ficam em state/zabbix-db,
diretorio excluido do versionamento.

A plataforma sobe automaticamente com make up.

### Acesso pelo Windows

Executar no PowerShell:

    ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8081:127.0.0.1:8081 -p 2222 aluno@127.0.0.1

Abrir no navegador:

    http://127.0.0.1:8081

O tunel SSH e utilizado exclusivamente para administracao.

A coleta de monitoramento utiliza a rede de dados,
sem depender da rede fora de banda.

A configuracao dos hosts, agentes, SNMP, triggers,
mapas, dashboards e notificacoes sera versionada
na etapa seguinte.

## Monitoramento Zabbix

O Zabbix Agent 2 monitora os servidores:

- dns
- web
- api
- db

A coleta passiva utiliza TCP 10050 na rede de dados.

Os roteadores r-matriz e r-filial utilizam SNMP v2c,
com coleta restrita ao Zabbix Server.

As interfaces de dados sao descobertas automaticamente
por LLD, com coleta de trafego, erros e estado operacional.

O monitoramento ICMP verifica os roteadores, a WAN
e os equipamentos implantados na filial.

Provisionar os hosts e exportar as configuracoes:

    make zabbix-provisionar

Os arquivos exportados ficam em:

    monitoring/zabbix/templates/

A senha administrativa e solicitada interativamente
e nao fica armazenada no script.

As credenciais SNMP e PostgreSQL deste laboratorio
sao ficticias e nao devem ser reutilizadas.

## Cenario web e triggers do Zabbix

Provisionar os itens, cenario web e triggers:

    make zabbix-alertas

O cenario CP Loja e executado a cada 20 segundos.

Passo 1: GET /produtos, HTTP 200 e verificacao
do campo nome na resposta.

Passo 2: POST /pedidos, HTTP 201 e verificacao
do campo valor_total na resposta.

O cenario utiliza o dominio loja.cafeplanalto.lab
e cria pedidos sinteticos no banco da loja.

Os triggers personalizados utilizam o prefixo CP.

O monitoramento da WAN combina ICMP para o
roteador da filial e estado operacional SNMP
da interface eth1 do roteador da matriz.

Os triggers da LAN Filial e do cliente-carga
possuem dependencias para evitar cascata de alertas.

O DNS e monitorado pelo item net.dns executado
no agente do servidor web.

Os scripts de provisionamento solicitam a senha
administrativa interativamente.
