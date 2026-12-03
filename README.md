# Café Planalto

Trabalho prático da disciplina de **Projeto e Administração de Redes** — Sistemas de Informação — IFBA.

## Objetivo

Construir uma infraestrutura virtual que represente a matriz e a filial de uma loja, interligadas por um enlace WAN, e implementar monitoramento de rede, infraestrutura e aplicação com Zabbix, Prometheus, Alertmanager, Grafana, Loki e Alloy.

O laboratório permite acompanhar a disponibilidade, o desempenho, as métricas de negócio e os logs da aplicação, além de simular falhas e observar a geração de alertas e a recuperação dos serviços.

## Estado atual

O ambiente foi implementado e validado pela dupla. A infraestrutura completa possui:

- Dois roteadores Linux, três switches virtuais (Linux Bridges), três LANs e um enlace WAN com roteamento estático.
- 15 contêineres gerenciados pelo Containerlab e dois contêineres auxiliares (cAdvisor e Alloy).
- Loja virtual com CoreDNS, Nginx, FastAPI e PostgreSQL.
- Geração contínua de carga com k6.
- Monitoramento com Zabbix Agent 2, SNMP v2c, ICMP, descoberta automática de interfaces e cenário web.
- Prometheus com 16 alvos de coleta e cinco sondagens Blackbox.
- Alertas de problema e recuperação pelo Telegram, via Zabbix e Alertmanager.
- Cinco dashboards provisionados no Grafana, centralização de logs com Loki e Alloy e acompanhamento de SLOs e Error Budget.
- Sete cenários de falhas ensaiados e aprovados pela dupla.

O procedimento de desligamento completo da máquina virtual e inicialização posterior com `make up` foi validado em 03/12/2026, após a desmontagem prévia do laboratório com `make down`. Nesse teste, os 17 contêineres foram iniciados, os 16 alvos do Prometheus ficaram UP e as cinco sondagens Blackbox foram bem-sucedidas, sem necessidade de iniciar manualmente agentes ou exporters.

## Arquitetura e topologia

A matriz concentra os serviços da aplicação e as ferramentas de monitoramento. A filial contém o cliente gerador de carga e o Blackbox Exporter, que realizam acessos pela WAN.

```mermaid
flowchart TB
    subgraph matriz["Matriz"]
        RM["r-matriz"]
        SS["sw-servicos"]
        SG["sw-gerencia"]
        RM ---|"eth2"| SS
        RM ---|"eth3"| SG
        SS --- DNS["CoreDNS"]
        SS --- WEB["Nginx"]
        SS --- API["FastAPI"]
        SS --- DB["PostgreSQL da loja"]
        SG --- ZS["Zabbix Server"]
        SG --- ZW["Zabbix Web"]
        SG --- ZD["PostgreSQL do Zabbix"]
        SG --- PR["Prometheus"]
        SG --- AM["Alertmanager"]
        SG --- GF["Grafana"]
        SG --- LK["Loki"]
        PR -.- CA["cAdvisor"]
        PR -.- AL["Alloy"]
    end
    RM ---|"WAN 10.0.0.0/30"| RF
    subgraph filial["Filial"]
        RF["r-filial"]
        SF["sw-filial"]
        RF ---|"eth2"| SF
        SF --- KC["Cliente k6"]
        SF --- BB["Blackbox Exporter"]
    end
```

O diagrama representa a rede de dados. A rede de gerência fora de banda foi omitida para facilitar a leitura. As ligações pontilhadas indicam que cAdvisor e Alloy compartilham o namespace de rede do Prometheus.

### Redes

| Rede | Sub-rede | Gateway na rede de dados |
|---|---|---|
| WAN | `10.0.0.0/30` | Enlace ponto a ponto entre os roteadores |
| LAN Serviços | `172.20.10.0/24` | `172.20.10.1` |
| LAN Gerência | `172.20.99.0/24` | `172.20.99.1` |
| LAN Filial | `172.20.20.0/24` | `172.20.20.1` |
| Gerência fora de banda | `172.30.0.0/24` | Rede de administração do Docker/Containerlab |

### Endereçamento dos nós

| Nó | Endereço de dados | Função |
|---|---|---|
| r-matriz | `10.0.0.1`, `172.20.10.1`, `172.20.99.1` | Roteamento da matriz |
| r-filial | `10.0.0.2`, `172.20.20.1` | Roteamento da filial |
| dns | `172.20.10.10` | CoreDNS |
| web | `172.20.10.20` | Nginx |
| api | `172.20.10.21` | FastAPI |
| db | `172.20.10.22` | PostgreSQL da loja |
| cliente-carga | `172.20.20.20` | k6 |
| sonda | `172.20.20.30` | Blackbox Exporter |
| zabbix-server | `172.20.99.10` | Zabbix Server |
| zabbix-web | `172.20.99.11` | Interface web do Zabbix |
| zabbix-db | `172.20.99.12` | PostgreSQL do Zabbix |
| prometheus | `172.20.99.20` | Coleta e armazenamento de métricas |
| alertmanager | `172.20.99.21` | Gerenciamento de alertas |
| grafana | `172.20.99.22` | Visualização |
| loki | `172.20.99.23` | Armazenamento e consulta de logs |
| cAdvisor | `172.20.99.20:8080` | Métricas de contêineres |
| Alloy | `172.20.99.20:12345` | Coleta e encaminhamento de logs |

O tráfego de monitoramento interno utiliza a rede de dados, e não as interfaces `eth0` de gerência fora de banda. O roteamento entre as LANs é estático. As interfaces de gerência fora de banda permitem a administração e a comunicação externa necessária, como o envio de notificações.

## Requisitos

### Hardware do ambiente utilizado

- 4 vCPUs.
- 8 GB de memória RAM.
- 40 GB de armazenamento.

### Software e acesso

- Ubuntu Server 24.04 LTS.
- Docker Engine com suporte a `docker build`.
- Containerlab.
- Git, GNU Make, Python 3, curl e jq.
- Permissão para executar comandos Docker e utilizar `sudo`.
- Conectividade com a internet para obtenção de imagens, dependências e envio de notificações externas.

O ambiente utilizado foi uma máquina virtual Ubuntu Server no VirtualBox, administrada via SSH a partir do Windows. O acesso SSH do ambiente da dupla utiliza a porta local 2222 encaminhada para a VM.

## Tecnologias e versões

| Tecnologia | Versão utilizada | Finalidade |
|---|---|---|
| Ubuntu Server | 24.04 LTS | Sistema operacional da VM |
| Docker Engine | — | Contêineres |
| Containerlab | 0.83.0 | Topologia e enlaces virtuais |
| Alpine Linux | 3.22 | Base das imagens de rede |
| CoreDNS | 1.15.0 | Resolução DNS |
| Nginx | 1.28 | Servidor web e proxy reverso |
| FastAPI / Python | Python 3.12 | API da aplicação |
| PostgreSQL | 16 | Bancos de dados |
| k6 | 1.0.0 | Geração de carga |
| Zabbix | 8.0.0 LTS | Monitoramento de rede e infraestrutura |
| Prometheus | 3.5.0 | Métricas e avaliação de regras |
| Alertmanager | 0.28.1 | Gerenciamento de alertas |
| Node Exporter | 1.9.1 | Métricas de sistema |
| Nginx Exporter | 1.4.2 | Métricas do Nginx |
| PostgreSQL Exporter | 0.17.1 | Métricas do banco |
| Blackbox Exporter | 0.26.0 | Sondagens externas aos serviços |
| cAdvisor | 0.61.1 | Métricas de contêineres |
| Grafana | 12.0.2 | Dashboards e exploração de dados |
| Loki | 3.5.1 | Centralização de logs |
| Alloy | 1.9.1 | Coleta de logs |

As versões acima correspondem ao ambiente utilizado, e não a uma garantia de versões imutáveis para imagens com tags móveis. As dependências das imagens são definidas nos Dockerfiles do projeto.

## Implantação

### Obtenção do projeto

```bash
git clone https://github.com/carlosdanielos/cafeplanalto.git
cd cafeplanalto
```

Os requisitos de software e acesso devem estar atendidos antes da implantação. Para o acesso pelo Windows, o encaminhamento SSH da VM também deve estar configurado.

### Primeira implantação e provisionamento

```bash
make setup
```

Esse comando reúne a implantação da infraestrutura e o provisionamento do Zabbix. As credenciais necessárias são solicitadas interativamente. É necessário dispor dos dados de autenticação do Zabbix e, para as notificações, das credenciais do bot e do destinatário no Telegram.

**Atenção:** a execução integral de `make setup` em um ambiente totalmente limpo ainda não foi ensaiada. Os componentes e scripts de provisionamento foram validados durante o desenvolvimento.

### Ambiente previamente configurado

| Comando | Finalidade |
|---|---|
| `make up` | Construir imagens, implantar a topologia e iniciar os serviços, cAdvisor e Alloy |
| `make inspect` | Inspecionar os nós da topologia |
| `make zabbix-check` | Verificar visualização, retenção e notificações do Zabbix |
| `make down` | Remover os contêineres da topologia e os auxiliares |

Não é necessário executar `make setup` novamente a cada inicialização de um ambiente já provisionado.

Os dados persistentes do monitoramento ficam em `state/`, diretório que permanece fora do Git. O banco de pedidos da loja não possui a mesma garantia de persistência após a recriação dos contêineres. Realize os backups descritos na seção de operação antes de executar `make down`.

## Interfaces de monitoramento

Após a implantação, abra outra janela do PowerShell no Windows e estabeleça os túneis SSH:

```powershell
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -L 127.0.0.1:8081:127.0.0.1:8081 -L 127.0.0.1:9090:127.0.0.1:9090 -L 127.0.0.1:9093:127.0.0.1:9093 -L 127.0.0.1:3000:127.0.0.1:3000 -p 2222 aluno@127.0.0.1
```

Mantenha essa janela aberta durante o uso das interfaces.

| Ferramenta | Endereço no navegador do Windows |
|---|---|
| Zabbix | [http://127.0.0.1:8081](http://127.0.0.1:8081) |
| Prometheus | [http://127.0.0.1:9090](http://127.0.0.1:9090) |
| Prometheus — Targets | [http://127.0.0.1:9090/targets](http://127.0.0.1:9090/targets) |
| Prometheus — Alerts | [http://127.0.0.1:9090/alerts](http://127.0.0.1:9090/alerts) |
| Alertmanager | [http://127.0.0.1:9093](http://127.0.0.1:9093) |
| Grafana | [http://127.0.0.1:3000](http://127.0.0.1:3000) |

O túnel SSH é utilizado para administração e visualização. A coleta de métricas e as sondagens internas utilizam a rede de dados do laboratório. Loki, Alloy e exporters não precisam ser expostos ao navegador para a operação normal.

## DNS

### Resolução interna

- Servidor CoreDNS: `172.20.10.10:53`.
- Zona: `cafeplanalto.lab`.
- Loja: `loja.cafeplanalto.lab`.
- Arquivo de registros: `network/dns/db.cafeplanalto.lab`.

Teste a partir da filial:

```bash
docker exec clab-cafeplanalto-cliente-carga \
    dig @172.20.10.10 loja.cafeplanalto.lab +short
```

O domínio da loja resolve para o servidor web (`172.20.10.20`). O CoreDNS atende pela rede de dados, na LAN Serviços.

### Resolução externa

As consultas externas são encaminhadas pelo CoreDNS aos resolvedores `1.1.1.1` e `8.8.8.8`. Essa configuração foi incorporada às imagens `cafeplanalto/dns:0.1` e `cafeplanalto/dns:0.2`.

A máquina virtual utilizada também foi configurada com esses resolvedores por meio do arquivo complementar do Netplan `/etc/netplan/99-cafeplanalto-dns.yaml`, preservando DHCP, endereço IP e gateway da VM. Essa configuração é específica do ambiente utilizado.

## Aplicação da loja

A aplicação utiliza uma arquitetura de três camadas:

| Camada | Endereço | Função |
|---|---|---|
| Nginx | `172.20.10.20:80` | Interface web e proxy reverso |
| FastAPI | `172.20.10.21:8000` | Lógica da aplicação |
| PostgreSQL | `172.20.10.22:5432` | Catálogo e pedidos |

Endereço interno: `http://loja.cafeplanalto.lab`.

### Endpoints

| Método e caminho | Finalidade |
|---|---|
| `GET /produtos` | Consultar o catálogo |
| `POST /pedidos` | Criar pedidos |
| `GET /health` | Verificar a saúde da aplicação e do banco |
| `GET /nginx_status` | Consultar o estado do Nginx |
| `GET /metrics` | Expor as métricas da API no endereço interno da FastAPI |
| `POST /admin/caos` | Configurar falhas artificiais na API |

### Testes da aplicação

Saúde da loja a partir da filial:

```bash
docker exec clab-cafeplanalto-cliente-carga \
    curl -fsS --max-time 10 http://loja.cafeplanalto.lab/health
```

Resultado esperado:

```json
{"status":"ok","db":"ok"}
```

Consulta ao catálogo:

```bash
docker exec clab-cafeplanalto-cliente-carga \
    curl -fsS http://loja.cafeplanalto.lab/produtos
```

Consulta aos pedidos:

```bash
docker exec clab-cafeplanalto-db \
    psql -U cafe_admin -d cafeplanalto -c "SELECT * FROM pedidos;"
```

A aplicação utiliza um pool de conexões com o banco. Os pedidos são sintéticos, gerados para os testes do laboratório. A persistência dos pedidos após a destruição da topologia não é garantida.

## Instrumentação da aplicação

A API expõe métricas no endpoint interno `http://172.20.10.21:8000/metrics`.

| Métrica | Finalidade |
|---|---|
| `http_requests_total` | Contagem de requisições HTTP |
| `http_request_duration_seconds` | Duração das requisições HTTP |
| `pedidos_criados_total` | Contagem de pedidos criados |
| `pedidos_valor_reais_total` | Valor acumulado dos pedidos |
| `db_pool_conexoes_em_uso` | Conexões em uso no pool do banco |

Os logs de requisições são registrados em JSON na saída padrão da API e encaminhados ao Loki pelo Alloy. A aplicação também possui mecanismos de injeção de latência e erros HTTP para os ensaios de falhas.

## Gerador de carga

O `cliente-carga` utiliza k6 na LAN Filial e acessa a loja pelo domínio `loja.cafeplanalto.lab`.

- Taxa programada: 10 requisições por segundo.
- Distribuição programada: 80% de consultas ao catálogo e 20% de criação de pedidos.
- Execução contínua em ciclos de 10 minutos.
- Inicialização automática com `make up`.

A geração de carga permite observar as métricas e os logs da aplicação em condições normais e durante falhas.

## Zabbix

O Zabbix é responsável pelo monitoramento de rede, infraestrutura e disponibilidade dos serviços.

### Componentes

| Componente | Endereço de dados |
|---|---|
| Zabbix Server | `172.20.99.10:10051` |
| Zabbix Web | `172.20.99.11:8080` |
| PostgreSQL do Zabbix | `172.20.99.12:5432` |

O banco do Zabbix é independente do banco da loja. Seus dados persistentes ficam em `state/zabbix-db`, fora do versionamento.

### Monitoramento com Agent 2, SNMP e ICMP

O Zabbix Agent 2 monitora os servidores `dns`, `web`, `api` e `db`, com coleta passiva pela porta TCP 10050 na rede de dados.

Os roteadores `r-matriz` e `r-filial` utilizam SNMP v2c, com coleta restrita ao Zabbix Server. A descoberta automática de baixo nível (LLD) permite monitorar as interfaces de dados, incluindo tráfego, erros e estado operacional.

O monitoramento ICMP verifica os roteadores, a WAN e os equipamentos implantados na filial.

### Cenário web e triggers

O cenário **CP Loja** é executado a cada 20 segundos, utilizando o domínio `loja.cafeplanalto.lab`:

| Passo | Requisição | Validação |
|---|---|---|
| 1 | `GET /produtos` | HTTP 200 e presença do campo `nome` |
| 2 | `POST /pedidos` | HTTP 201 e presença do campo `valor_total` |

O cenário cria pedidos sintéticos no banco da loja. Os triggers personalizados utilizam o prefixo `CP:`.

O monitoramento da WAN combina ICMP para o roteador da filial e o estado operacional SNMP da interface `eth1` do roteador da matriz. Os triggers da LAN Filial e do cliente de carga possuem dependências para reduzir cascatas de alertas. O DNS é monitorado pelo item `net.dns`, executado no agente do servidor web.

### Índices SNMP dinâmicos

Os índices SNMP das interfaces virtuais podem mudar quando o Containerlab recria a infraestrutura. Para evitar referências a índices fixos, foram implementados três itens permanentes no `r-matriz`:

| Item | Finalidade |
|---|---|
| `cp.wan.oper` | Estado operacional da WAN |
| `cp.wan.rx` | Taxa de recebimento em bps |
| `cp.wan.tx` | Taxa de transmissão em bps |

Os itens localizam a interface `eth1` pelo nome, utilizando índices SNMP dinâmicos. Os itens de tráfego utilizam contadores de 64 bits, pré-processamento **Change per second** e multiplicador 8 para conversão em bits por segundo.

A solução foi validada com `make down` e `make up`, em um ensaio no qual o índice SNMP mudou de 70 para 129. A coleta e o mapa permaneceram funcionando sem reconfiguração manual. A descoberta LLD permanece habilitada.

### Visualização

- Mapa: **Cafe Planalto - Topologia** (ID 2 no ambiente validado).
- Dashboard: **Cafe Planalto - Infraestrutura** (ID 439 no ambiente validado).
- Página **Rede e Disponibilidade**: 8 widgets.
- Página **Servidores e Aplicacao**: 12 widgets.

Os IDs são específicos da instalação utilizada. O mapa e o dashboard foram preservados nas reconstruções do laboratório.

### Comunicação externa

O parâmetro `ZBX_SOURCEIP` foi removido da topologia para permitir a seleção automática do endereço de origem conforme a tabela de roteamento. O parâmetro `ZBX_LISTENIP` permanece configurado como `172.20.99.10`.

As coletas internas utilizam a interface `eth1`, enquanto as notificações externas utilizam `eth0`. O tráfego de monitoramento foi validado com `tcpdump` na interface `ger-zsrv`.

### Política de retenção

A limpeza automática de dados (housekeeping) permanece habilitada.

| Tipo de dado | Período |
|---|---|
| Histórico detalhado | 7 dias |
| Tendências | 30 dias |
| Eventos de triggers | 90 dias |

Os períodos de histórico e tendências são sobrescritos globalmente pelo Zabbix.

### Notificações pelo Telegram

O Zabbix utiliza o webhook do Telegram para enviar notificações de problema e recuperação. A ação **CP - Alertas Telegram** considera:

- Grupo de hosts **Cafe Planalto**.
- Eventos com prefixo `CP:`.
- Severidade Warning ou superior.

O destinatário `cp-notificacoes` possui permissão de leitura sobre os hosts monitorados e utiliza o fuso horário `America/Bahia`.

O envio de notificações foi validado durante os ensaios de falhas. As credenciais reais devem permanecer fora do Git.

### Provisionamento e verificação

Após a implantação da infraestrutura, o comando abaixo permite provisionar o Zabbix:

```bash
make zabbix-provisionar
```

Ele reúne as etapas de cadastro de hosts e templates, itens, cenários web e triggers, importação do mapa e dashboard, política de retenção e configuração das notificações Telegram.

Os comandos individuais permanecem disponíveis:

| Comando | Finalidade |
|---|---|
| `make zabbix-alertas` | Itens, cenário web e triggers |
| `make zabbix-visualizacao` | Mapa e dashboard |
| `make zabbix-retencao` | Política de retenção |
| `make zabbix-notificacoes` | Notificações Telegram |
| `make zabbix-check` | Verificação de visualização, retenção e notificações |

Os scripts utilizam a API do Zabbix e solicitam credenciais interativamente. Os arquivos exportados ficam em `monitoring/zabbix/templates/`. A execução repetida dos scripts foi validada sem duplicação dos objetos existentes.

## Prometheus e Alertmanager

O Prometheus realiza a coleta e o armazenamento de métricas pela rede de dados. As fontes incluem:

| Fonte | Métricas ou sondagens |
|---|---|
| FastAPI | Requisições, duração, pedidos, valores e pool de conexões |
| Node Exporter | CPU, memória, sistema de arquivos, disco, carga e rede |
| PostgreSQL Exporter | Métricas do banco de dados |
| Nginx Exporter | Métricas do servidor web |
| cAdvisor | Recursos utilizados pelos contêineres |
| Blackbox Exporter | Sondagens realizadas a partir da filial |

O ambiente completo possui 16 alvos de coleta e cinco sondagens Blackbox. O cAdvisor monitora os 17 contêineres do laboratório. O Blackbox Exporter está na filial, permitindo observar a disponibilidade dos serviços a partir dessa rede.

O script `monitoring/zabbix/agents/start-agent.sh` inicia os agentes e exporters associados aos servidores. Após a correção validada no commit `ac583cf`, ele aguarda a disponibilidade do Agent 2 por até 30 segundos antes de prosseguir com a inicialização dos exporters.

O Prometheus avalia regras de alerta para falhas operacionais e violações dos objetivos de nível de serviço. O Alertmanager recebe os alertas e envia notificações de problema e recuperação pelo Telegram.

Os arquivos de configuração e regras são versionados no projeto; os segredos do Alertmanager permanecem em `state/alertmanager-secret/`, fora do versionamento.

## Grafana

O Grafana utiliza Prometheus e Loki como fontes de dados e disponibiliza cinco dashboards provisionados automaticamente.

| Dashboard | Finalidade | Acesso local |
|---|---|---|
| USE | Utilização, saturação e erros da infraestrutura | [cp-use](http://127.0.0.1:3000/d/cp-use) |
| RED | Taxa de requisições, erros e duração | [cp-red](http://127.0.0.1:3000/d/cp-red) |
| Negócio | Pedidos e faturamento | [cp-negocio](http://127.0.0.1:3000/d/cp-negocio) |
| SLO e Error Budget | Indicadores e objetivos de nível de serviço | [cp-slo](http://127.0.0.1:3000/d/cp-slo) |
| Logs | Investigação de eventos e falhas | [cp-logs](http://127.0.0.1:3000/d/cp-logs) |

Os links utilizam os túneis SSH descritos anteriormente. Os dashboards permitem acompanhar o comportamento da aplicação, da infraestrutura e dos indicadores de negócio durante os ensaios.

## Loki e Alloy

O Loki centraliza o armazenamento e a consulta dos logs. O Alloy coleta e encaminha os logs dos contêineres `dns`, `web`, `api`, `db` e `cliente-carga`.

Os logs JSON da API permitem investigar requisições, erros HTTP e problemas de desempenho. A integração entre métricas e logs no Grafana facilita a correlação de eventos durante os ensaios. O dashboard RED possui ligação com a investigação de logs.

A retenção configurada no Loki é de sete dias. A disponibilidade do Loki pode ser verificada pelo endpoint interno `http://172.20.99.23:3100/ready`.

## Objetivos de nível de serviço (SLOs)

Janela de avaliação: **7 dias**.

| Indicador | Objetivo |
|---|---|
| Disponibilidade HTTP | 99,5% |
| Requisições atendidas em até 300 ms | 95% |

O Error Budget representa a margem de falhas ou de violações de latência admitida por cada objetivo. Os indicadores consideram as amostras disponíveis na janela configurada, incluindo os ensaios realizados.

Os alertas associados a violações históricas de SLO podem permanecer ativos mesmo após a recuperação dos serviços. Uma infraestrutura atualmente disponível não implica cumprimento automático dos objetivos na janela de avaliação.

## Ensaios de falhas

Os sete cenários abaixo foram ensaiados e aprovados pela dupla.

| Falha | Injeção | Recuperação |
|---|---|---|
| Queda da WAN | `make wan-down` | `make wan-up` |
| Remoção de rota estática | `make rota-down` | `make rota-up` |
| Degradação da WAN | `make wan-degradar` | `make wan-normal` |
| Indisponibilidade do PostgreSQL | `make db-down` | `make db-up` |
| Lentidão da API | `make caos-latencia` | `make caos-reset` |
| Erros HTTP 500 | `make caos-erros` | `make caos-reset` |
| Indisponibilidade do DNS | `make dns-down` | `make dns-up` |

A degradação da WAN utiliza latência de 300 ms e perda de 5%. A lentidão artificial da API utiliza 800 ms, e a taxa configurada de erros HTTP 500 é de 20%. A falha de PostgreSQL e a falha de DNS são simuladas com `docker pause`.

O comando `make wan-up` também restaura as rotas estáticas associadas à WAN. O comando `make caos-reset` desativa a latência e os erros artificiais da API.

Execute um cenário por vez. Observe as métricas, os problemas do Zabbix, os alertas do Prometheus/Alertmanager, os dashboards e as notificações pertinentes. Ao final de cada cenário, execute o comando de recuperação correspondente e confirme o retorno dos serviços ao estado normal.

## Operação do laboratório

### Inicialização da máquina virtual

No ambiente da dupla, inicie a VM pelo VirtualBox e conecte-se pelo PowerShell:

```powershell
ssh -p 2222 aluno@127.0.0.1
```

No Ubuntu:

```bash
cd ~/projetos/cafeplanalto
date
timedatectl
free -h
df -h /
sudo systemctl start docker
```

Compare o horário da VM com o relógio do Windows antes de iniciar o monitoramento. O fuso utilizado é `America/Bahia`.

### Inicialização da infraestrutura

```bash
make up
```

Esse procedimento pressupõe que o laboratório foi desmontado antes do último desligamento. Caso a VM tenha sido desligada com os contêineres em execução, não presuma que as interfaces e rotas de dados foram restauradas automaticamente pelo Docker.

### Verificações de funcionamento

Após a estabilização dos serviços, confira os contêineres:

```bash
docker ps --format 'table {{.Names}}\t{{.Status}}'
```

Verifique a loja a partir da filial:

```bash
docker exec clab-cafeplanalto-cliente-carga \
    curl -fsS --max-time 10 http://loja.cafeplanalto.lab/health
```

Verifique os alvos e sondagens do Prometheus:

```bash
for q in 'sum(up)' 'count(up)' 'sum(probe_success)' \
    'count(container_memory_working_set_bytes{name!=""})'
do
    echo "===== $q ====="
    curl -fsSG http://127.0.0.1:9090/api/v1/query \
        --data-urlencode "query=$q" |
        jq -c '[.data.result[].value[1]]'
done
```

Verifique o Zabbix:

```bash
make zabbix-check
```

Verifique Grafana, Alertmanager, Loki e cAdvisor:

```bash
curl -fsS http://127.0.0.1:3000/api/health
curl -fsS http://127.0.0.1:9093/-/ready

docker exec clab-cafeplanalto-prometheus \
    curl -sS -i http://172.20.99.23:3100/ready

docker inspect --format '{{.State.Health.Status}}' cafeplanalto-cadvisor
```

| Verificação | Resultado esperado |
|---|---|
| Contêineres em execução | 17 |
| Loja | `{"status":"ok","db":"ok"}` |
| `sum(up)` | 16 |
| `count(up)` | 16 |
| `sum(probe_success)` | 5 |
| Contêineres monitorados pelo cAdvisor | 17 |
| Zabbix | Visualização, retenção e configurações de notificações validadas |
| Grafana | `"database": "ok"` |
| Alertmanager | Pronto para receber alertas |
| Loki | HTTP 200 e `ready` |
| cAdvisor | `healthy` |

Durante a inicialização, o Loki pode responder temporariamente HTTP 503 enquanto o ingester ainda não está pronto. Repita a consulta após o intervalo informado na resposta. Os alvos do Prometheus também podem levar alguns ciclos de coleta para estabilizar.

Abra os túneis SSH e confirme nas interfaces web a disponibilidade dos dashboards e a presença de métricas e logs recentes. A configuração de notificações preservada não substitui uma verificação de entrega pelo Telegram.

### Backup dos bancos de dados

Antes de desmontar o laboratório, recupere eventuais falhas simuladas e confirme que os dois bancos estão disponíveis.

No diretório do projeto, execute o bloco abaixo no Bash. Ele cria os dumps em um diretório privado fora do repositório e interrompe a operação de backup caso algum comando falhe:

```bash
(
    set -e
    umask 077
    BACKUP="$HOME/backups-cafeplanalto/$(date +%Y%m%d-%H%M%S)"
    mkdir -p "$BACKUP"

    docker exec clab-cafeplanalto-zabbix-db \
        pg_dump -Fc -U zabbix zabbix \
        > "$BACKUP/zabbix.dump"

    docker exec clab-cafeplanalto-db \
        pg_dump -Fc -U cafe_admin cafeplanalto \
        > "$BACKUP/cafeplanalto.dump"

    for arquivo in "$BACKUP"/*.dump; do
        test -s "$arquivo"
        docker exec -i clab-cafeplanalto-zabbix-db \
            pg_restore -l < "$arquivo" > /dev/null
        echo "OK: $arquivo"
    done

    ls -lh "$BACKUP"
    echo "Backups validados estruturalmente: $BACKUP"
)
```

Prossiga somente se os dois arquivos forem gerados com sucesso e validados. A listagem de conteúdo pelo `pg_restore -l` é uma verificação estrutural, não um teste de restauração integral. Os backups do Zabbix podem conter informações sensíveis e não devem ser enviados ao GitHub.

### Encerramento do laboratório

Após a recuperação das falhas e a validação dos backups:

```bash
make down
docker ps
```

Confirme que os contêineres do laboratório não estão mais em execução e, então, desligue a VM:

```bash
sudo shutdown -h now
```

A desmontagem prévia evita a situação observada em que o Docker reiniciava os contêineres após o boot sem a configuração completa dos enlaces, IPs e rotas do Containerlab. O procedimento `make down` seguido de desligamento e posterior `make up` foi validado no ambiente utilizado.

Não remova o diretório `state/`, os volumes Docker, os backups ou as imagens como parte do encerramento normal.

## Segurança e persistência

As credenciais SNMP e PostgreSQL de exemplo são fictícias e exclusivas do laboratório isolado. Elas não devem ser reutilizadas em produção.

As credenciais administrativas, tokens reais de bots e arquivos locais com segredos devem permanecer fora do repositório. Os scripts de provisionamento solicitam as credenciais necessárias interativamente.

Os diretórios de estado do Zabbix, Prometheus, Alertmanager, Grafana, Loki e Alloy são mantidos em `state/`, fora do versionamento. A preservação das configurações do Zabbix foi confirmada após a reconstrução da topologia. O banco de dados da loja utiliza armazenamento cuja reutilização após a destruição do contêiner não é garantida; por isso, os dumps devem ser preservados quando houver interesse em manter os pedidos.

## Limitações

- As métricas de CPU e memória do Node Exporter podem refletir recursos compartilhados da VM, e não exclusivamente os recursos de cada contêiner.
- Os SLOs utilizam o histórico disponível na janela configurada, incluindo os períodos de falhas simuladas.
- As notificações externas dependem da resolução DNS e da conectividade com a internet.
- A sincronização automática do relógio por NTP estava inativa no ambiente validado. O horário deve ser conferido antes da inicialização.
- A persistência dos pedidos da loja não é garantida após a destruição e recriação dos contêineres.
- A implantação integral em um ambiente limpo com `make setup` e a restauração integral dos backups ainda não foram ensaiadas.
- A preservação integral de todos os dados históricos de monitoramento após cada reconstrução não foi auditada.
- As falhas de disponibilidade do PostgreSQL e do DNS são simuladas por `docker pause`, e não por uma falha física ou corrupção de dados.
- O procedimento operacional validado exige a desmontagem com `make down` antes do desligamento da VM e a implantação com `make up` após sua inicialização.
- O ambiente é acadêmico e não foi projetado como uma infraestrutura de produção com alta disponibilidade.


## Recuperacao apos docker stop

As falhas de DNS e PostgreSQL foram validadas
utilizando docker stop, conforme o enunciado.

Comandos de recuperacao:

    make dns-up
    make db-up

Para recuperar ambos os servicos:

    make servicos-up

O script de recuperacao restaura os containers,
enlaces, enderecos IP, rotas e agentes de
monitoramento sem reconstruir o laboratorio.

A aplicacao pode precisar de alguns segundos
para restabelecer suas conexoes.
