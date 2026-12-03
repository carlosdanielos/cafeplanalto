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

## Indices SNMP dinamicos

Os indices SNMP das interfaces virtuais podem mudar
quando o Containerlab recria a infraestrutura.

Para evitar referencias a indices fixos, foram
implementados tres itens permanentes no r-matriz:

- cp.wan.oper: estado operacional da WAN.
- cp.wan.rx: taxa de recebimento em bps.
- cp.wan.tx: taxa de transmissao em bps.

Os itens localizam a interface eth1 pelo nome,
utilizando indices SNMP dinamicos.

Os itens de trafego utilizam contadores de 64 bits,
Change per second e multiplicador 8.

A solucao foi validada mediante make down e make up,
com alteracao do indice SNMP de 70 para 129.

A coleta e o mapa permaneceram funcionando sem
necessidade de reconfiguracao manual.

A descoberta automatica LLD permanece habilitada.

## Resolucao DNS externa

O CoreDNS continua responsavel pela zona interna
cafeplanalto.lab, no endereco 172.20.10.10.

As consultas externas sao encaminhadas para os
servidores DNS 1.1.1.1 e 8.8.8.8.

A maquina virtual utiliza os mesmos resolvedores
externos, configurados em um arquivo complementar
do Netplan:

/etc/netplan/99-cafeplanalto-dns.yaml

O DHCP, o endereco IP e o gateway da VM foram
preservados.

## Comunicacao externa do Zabbix

O parametro ZBX_SOURCEIP foi removido da topologia
para permitir a selecao automatica do endereco de
origem conforme a tabela de roteamento.

O parametro ZBX_LISTENIP permanece configurado
como 172.20.99.10.

As coletas internas utilizam a interface eth1,
enquanto as notificacoes externas utilizam eth0.

O trafego de monitoramento foi validado com tcpdump
na interface ger-zsrv.

## Politica de retencao do Zabbix

A limpeza automatica de dados (housekeeping)
permanece habilitada.

Periodos definidos:

- Historico detalhado: 7 dias.
- Tendencias: 30 dias.
- Eventos de triggers: 90 dias.

Os periodos de historico e tendencias sao
sobrescritos globalmente pelo Zabbix.

## Notificacoes pelo Telegram

O Zabbix utiliza o webhook oficial do Telegram
para enviar notificacoes de problema e recuperacao.

A acao CP - Alertas Telegram considera:

- Grupo de hosts Cafe Planalto.
- Eventos com o prefixo CP:.
- Severidade Warning ou superior.

O destinatario cp-notificacoes possui permissao
de leitura sobre os hosts monitorados.

As notificacoes foram validadas mediante ensaios
de falhas de rede e lentidao da aplicacao.

As credenciais reais nao sao armazenadas no Git.

## Provisionamento complementar do Zabbix

Os seguintes comandos permitem reproduzir as
configuracoes de monitoramento:

- make zabbix-alertas
- make zabbix-visualizacao
- make zabbix-retencao
- make zabbix-notificacoes

Os scripts utilizam a API do Zabbix e solicitam
as credenciais necessarias durante a execucao.

O mapa e o dashboard sao armazenados em arquivos
YAML no diretorio monitoring/zabbix/templates/.

A execucao repetida dos scripts foi validada
sem duplicacao dos objetos existentes.

## Provisionamento unificado do Zabbix

Apos a implantacao da infraestrutura, execute:

make zabbix-provisionar

O comando executa sequencialmente:

1. Cadastro de hosts e templates.
2. Itens, cenarios web e triggers.
3. Importacao do mapa e dashboard.
4. Politica de retencao.
5. Configuracao das notificacoes Telegram.

Para verificar as configuracoes de visualizacao,
retencao e notificacoes, execute:

make zabbix-check

Os comandos individuais permanecem disponiveis.

As senhas e credenciais necessarias sao solicitadas
interativamente durante o provisionamento.

O destinatario das notificacoes utiliza o fuso
horario America/Bahia.

A correcao do encaminhamento DNS externo foi
incorporada as imagens cafeplanalto/dns:0.1
e cafeplanalto/dns:0.2.

## Implantacao completa

Requisitos:
- Ubuntu Server 24.04 LTS.
- 4 vCPUs, 8 GB de RAM e disco de 40 GB.
- Docker, Containerlab, Python 3, curl, jq e Make.

Comando de implantacao e provisionamento:

    make setup

As credenciais sao solicitadas interativamente.
Os arquivos com segredos permanecem em state/,
fora do Git.

## Interfaces de monitoramento

- Zabbix: http://127.0.0.1:8081
- Prometheus: http://127.0.0.1:9090
- Alertmanager: http://127.0.0.1:9093
- Grafana: http://127.0.0.1:3000

## Observabilidade

O Prometheus coleta metricas da API, Node Exporter,
PostgreSQL Exporter, Nginx Exporter, cAdvisor e
Blackbox Exporter na filial.

O Alertmanager envia notificacoes pelo Telegram.
O Alloy encaminha os logs dos servicos para o Loki.

O Grafana possui cinco dashboards provisionados:
- USE: infraestrutura.
- RED: aplicacao.
- Negocio: pedidos e faturamento.
- SLO e Error Budget.
- Logs e investigacao.

## Objetivos de nivel de servico

Janela de avaliacao: 7 dias.

- Disponibilidade HTTP: 99,5%.
- Requisicoes atendidas em ate 300 ms: 95%.

Os alertas historicos de SLO podem permanecer ativos
apos a recuperacao das falhas.

## Ensaios de falhas

| Falha | Injecao | Recuperacao |
|---|---|---|
| Queda WAN | make wan-down | make wan-up |
| Rota removida | make rota-down | make rota-up |
| Degradacao WAN | make wan-degradar | make wan-normal |
| PostgreSQL | make db-down | make db-up |
| API lenta | make caos-latencia | make caos-reset |
| Erros HTTP | make caos-erros | make caos-reset |
| DNS | make dns-down | make dns-up |

Os sete cenarios foram ensaiados e aprovados pela dupla.

## Limitacoes

- CPU e memoria do Node Exporter podem refletir
  recursos compartilhados da VM.
- Os SLOs utilizam o historico disponivel.
- O Zabbix depende do DNS para notificacoes externas.
- Os testes de banco limpo e restauracao integral
  dos backups ainda nao foram realizados.
- A indisponibilidade do banco e DNS foi simulada
  com docker pause nos alvos do Makefile.
