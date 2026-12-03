#!/usr/bin/env python3

import json
import getpass
import urllib.request
from pathlib import Path


URL = "http://127.0.0.1:8081/api_jsonrpc.php"

TOKEN = None
HOSTS = {}

PING_WAN = "icmpping[10.0.0.2,3,200,56,1000]"
PING_GATEWAY = "icmpping[172.20.20.1,3,200,56,1000]"
PING_CLIENTE = "icmpping[172.20.20.20,3,200,56,1000]"

WAN_OPER = "cp.wan.oper"
WAN_LATENCIA = "icmppingsec[10.0.0.2,5,200,56,1000]"
WAN_PERDA = "icmppingloss[10.0.0.2,10,200,56,1000]"

DNS_KEY = (
    "net.dns[172.20.10.10,"
    "loja.cafeplanalto.lab,A,2,1]"
)

CPU_KEY = "system.cpu.util[,idle]"

SCENARIO = "CP Loja"


def api(method, params):
    headers = {
        "Content-Type": "application/json-rpc"
    }

    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "id": 1,
    }

    request = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode(),
        headers=headers,
    )

    with urllib.request.urlopen(
        request, timeout=60
    ) as response:
        result = json.load(response)

    if "error" in result:
        raise RuntimeError(
            f"{method}: {result['error']}"
        )

    return result["result"]


def carregar_hosts():
    nomes = [
        "dns", "web", "api", "db",
        "r-matriz", "r-filial",
        "wan-matriz", "filial-gateway",
        "cliente-carga",
    ]

    dados = api("host.get", {
        "filter": {"host": nomes},
        "output": ["hostid", "host"],
        "selectInterfaces": [
            "interfaceid", "main", "type", "ip"
        ],
    })

    for host in dados:
        HOSTS[host["host"]] = host

    faltantes = set(nomes) - set(HOSTS)

    if faltantes:
        raise RuntimeError(
            f"Hosts ausentes: {sorted(faltantes)}"
        )


def interface(host, tipo):
    for iface in HOSTS[host]["interfaces"]:
        if (
            int(iface["type"]) == tipo
            and int(iface["main"]) == 1
        ):
            return iface["interfaceid"]

    raise RuntimeError(
        f"Interface tipo {tipo} ausente em {host}"
    )


def item(
    host, nome, key,
    tipo=3, valor=3,
    intervalo="15s",
    unidade="",
    oid=None,
):
    hostid = HOSTS[host]["hostid"]

    existentes = api("item.get", {
        "hostids": [hostid],
        "filter": {"key_": [key]},
        "output": [
            "itemid", "key_", "status", "delay"
        ],
    })

    if existentes:
        existente = existentes[0]

        print(
            f"Item existente: {host} / {key}"
        )

        if existente["status"] == "1":
            api("item.update", {
                "itemid": existente["itemid"],
                "status": 0,
            })

        return existente["itemid"]

    dados = {
        "hostid": hostid,
        "name": nome,
        "key_": key,
        "type": tipo,
        "value_type": valor,
        "delay": intervalo,
        "history": "7d",
        "trends": "30d",
        "units": unidade,
        "tags": [
            {"tag": "projeto", "value": "cafeplanalto"}
        ],
    }

    if tipo == 0:
        dados["interfaceid"] = interface(host, 1)

    if tipo == 20:
        dados["interfaceid"] = interface(host, 2)
        dados["snmp_oid"] = oid

    resultado = api("item.create", dados)

    print(f"Item criado: {host} / {key}")

    return resultado["itemids"][0]


def trigger(nome, expressao, prioridade, deps=()):
    nome = "CP: " + nome

    existentes = api("trigger.get", {
        "filter": {"description": [nome]},
        "output": ["triggerid"],
    })

    dados = {
        "description": nome,
        "expression": expressao,
        "priority": prioridade,
        "status": 0,
        "type": 0,
        "dependencies": [
            {"triggerid": tid}
            for tid in deps
        ],
        "tags": [
            {
                "tag": "projeto",
                "value": "cafeplanalto"
            }
        ],
    }

    if len(existentes) > 1:
        raise RuntimeError(
            f"Trigger duplicado: {nome}"
        )

    if existentes:
        tid = existentes[0]["triggerid"]
        dados["triggerid"] = tid

        api("trigger.update", dados)

        print(f"Trigger atualizado: {nome}")

        return tid

    resultado = api("trigger.create", dados)

    print(f"Trigger criado: {nome}")

    return resultado["triggerids"][0]


def falha(host, key, quantidade=2):
    referencia = f"/{host}/{key}"

    return (
        f"count({referencia},#{quantidade})"
        f"={quantidade} and "
        f"max({referencia},#{quantidade})=0"
    )


def macro(host, nome, valor):
    hostid = HOSTS[host]["hostid"]

    existentes = api("usermacro.get", {
        "hostids": [hostid],
        "filter": {"macro": [nome]},
        "output": ["hostmacroid", "macro"],
    })

    if existentes:
        api("usermacro.update", {
            "hostmacroid":
                existentes[0]["hostmacroid"],
            "value": valor,
        })
    else:
        api("usermacro.create", {
            "hostid": hostid,
            "macro": nome,
            "value": valor,
        })


def criar_cenario():
    hostid = HOSTS["web"]["hostid"]

    existentes = api("httptest.get", {
        "hostids": [hostid],
        "filter": {"name": [SCENARIO]},
        "output": ["httptestid", "name"],
    })

    if existentes:
        print("Cenario web ja existe: CP Loja")
        return

    base = "http://loja.cafeplanalto.lab"

    api("httptest.create", {
        "hostid": hostid,
        "name": SCENARIO,
        "delay": "20s",
        "retries": 1,
        "status": 0,
        "steps": [
            {
                "name": "Catalogo",
                "no": 1,
                "url": base + "/produtos",
                "timeout": "5s",
                "status_codes": "200",
                "required": '"nome"\\s*:',
                "follow_redirects": 0,
            },
            {
                "name": "Pedido",
                "no": 2,
                "url": base + "/pedidos",
                "timeout": "5s",
                "status_codes": "201",
                "required": '"valor_total"\\s*:',
                "follow_redirects": 0,
                "posts": json.dumps({
                    "produto_id": 1,
                    "quantidade": 1,
                }),
                "headers": [
                    {
                        "name": "Content-Type",
                        "value": "application/json",
                    }
                ],
            },
        ],
    })

    print("Cenario web criado: CP Loja")


def monitorar_wan():
    item(
        "r-matriz",
        "CP WAN eth1 - estado operacional",
        WAN_OPER,
        tipo=20,
        intervalo="10s",
        oid=(
            '1.3.6.1.2.1.2.2.1.8'
            '["index",'
            '"1.3.6.1.2.1.31.1.1.1.1",'
            '"eth1"]'
        ),
    )

    item(
        "r-filial",
        "CP WAN - disponibilidade ICMP",
        PING_WAN,
        intervalo="10s",
    )

    item(
        "r-filial",
        "CP WAN - latencia ICMP",
        WAN_LATENCIA,
        valor=0,
        intervalo="10s",
        unidade="s",
    )

    item(
        "r-filial",
        "CP WAN - perda ICMP",
        WAN_PERDA,
        valor=0,
        intervalo="10s",
        unidade="%",
    )

    raiz = trigger(
        "WAN ou r-filial indisponivel",
        (
            f"({falha('r-filial', PING_WAN)})"
            " or "
            f"last(/r-matriz/{WAN_OPER})<>1"
        ),
        5,
    )

    trigger(
        "WAN com latencia elevada",
        (
            f"avg(/r-filial/{WAN_LATENCIA},1m)>0.15"
            f" and last(/r-filial/{PING_WAN})=1"
        ),
        2,
        [raiz],
    )

    trigger(
        "WAN com perda elevada",
        (
            f"avg(/r-filial/{WAN_PERDA},1m)>=5"
            f" and last(/r-filial/{PING_WAN})=1"
        ),
        2,
        [raiz],
    )

    return raiz

def monitorar_trafego_wan():
    host = "r-matriz"
    hostid = HOSTS[host]["hostid"]

    itens = [
        (
            "CP WAN - Bits received",
            "cp.wan.rx",
            "1.3.6.1.2.1.31.1.1.1.6",
        ),
        (
            "CP WAN - Bits sent",
            "cp.wan.tx",
            "1.3.6.1.2.1.31.1.1.1.10",
        ),
    ]

    for nome, key, oid_base in itens:

        existentes = api("item.get", {
            "hostids": [hostid],
            "filter": {"key_": [key]},
            "output": ["itemid", "name"],
        })

        if existentes:
            print(f"Item existente: {host} / {key}")
            continue

        oid_dinamico = (
            oid_base
            + '["index",'
            + '"1.3.6.1.2.1.31.1.1.1.1",'
            + '"eth1"]'
        )

        dados = {
            "hostid": hostid,
            "interfaceid": interface(host, 2),
            "name": nome,
            "key_": key,
            "type": 20,
            "value_type": 0,
            "snmp_oid": oid_dinamico,
            "delay": "10s",
            "history": "7d",
            "trends": "30d",
            "units": "bps",
            "status": 0,

            "preprocessing": [
                {
                    "type": 10,
                    "params": "",
                    "error_handler": 0,
                    "error_handler_params": "",
                },
                {
                    "type": 1,
                    "params": "8",
                    "error_handler": 0,
                    "error_handler_params": "",
                },
            ],

            "tags": [
                {
                    "tag": "projeto",
                    "value": "cafeplanalto",
                },
                {
                    "tag": "componente",
                    "value": "wan",
                },
            ],
        }

        api("item.create", dados)

        print(f"Item criado: {host} / {key}")

def monitorar_filial(raiz):
    item(
        "filial-gateway",
        "CP LAN Filial - disponibilidade",
        PING_GATEWAY,
        intervalo="20s",
    )

    gateway = trigger(
        "LAN Filial inacessivel",
        falha("filial-gateway", PING_GATEWAY, 3),
        4,
        [raiz],
    )

    item(
        "cliente-carga",
        "CP cliente-carga - disponibilidade",
        PING_CLIENTE,
        intervalo="30s",
    )

    trigger(
        "cliente-carga indisponivel",
        falha("cliente-carga", PING_CLIENTE, 3),
        4,
        [raiz, gateway],
    )


def monitorar_servidores():
    ips = {
        "dns": "172.20.10.10",
        "web": "172.20.10.20",
        "api": "172.20.10.21",
        "db": "172.20.10.22",
    }

    indisponibilidade = {}

    for host, ip in ips.items():
        key = f"icmpping[{ip},3,200,56,1000]"

        item(
            host,
            f"CP {host} - disponibilidade ICMP",
            key,
        )

        indisponibilidade[host] = trigger(
            f"Host {host} indisponivel",
            falha(host, key),
            4,
        )

        item(
            host,
            "CP CPU ociosa",
            CPU_KEY,
            tipo=0,
            valor=0,
            intervalo="30s",
            unidade="%",
        )

        trigger(
            f"CPU alta em {host}",
            (
                f"avg(/{host}/{CPU_KEY},2m)<20"
                f" and count(/{host}/{CPU_KEY},2m)>=2"
            ),
            2,
            [indisponibilidade[host]],
        )

    return indisponibilidade


def monitorar_servicos(hosts_down):
    servicos = [
        ("web", "172.20.10.20", 80, "Nginx"),
        ("api", "172.20.10.21", 8000, "FastAPI"),
        ("db", "172.20.10.22", 5432, "PostgreSQL"),
    ]

    for host, ip, porta, servico in servicos:
        key = f"net.tcp.service[tcp,{ip},{porta}]"

        item(
            host,
            f"CP {servico} - disponibilidade TCP",
            key,
        )

        trigger(
            f"{servico} indisponivel",
            falha(host, key),
            4,
        )

    item(
        "web",
        "CP DNS - resolucao da loja",
        DNS_KEY,
        tipo=0,
    )

    trigger(
        "DNS interno indisponivel",
        falha("web", DNS_KEY),
        4,
        [hosts_down["web"]],
    )


def monitorar_cenario():
    key = f"web.test.fail[{SCENARIO}]"

    indisponivel = trigger(
        "Loja - cenario web com falha",
        (
            f"count(/web/{key},#2)=2"
            f" and min(/web/{key},#2)>0"
        ),
        4,
    )

    catalogo = (
        f"web.test.time[{SCENARIO},Catalogo,resp]"
    )

    pedido = (
        f"web.test.time[{SCENARIO},Pedido,resp]"
    )

    trigger(
        "Loja - cenario web lento",
        (
            f"last(/web/{key})=0 and ("
            f"min(/web/{catalogo},#2)>0.5"
            " or "
            f"min(/web/{pedido},#2)>0.5)"
        ),
        3,
        [indisponivel],
    )


def evitar_alertas_duplicados():
    # Substitui o alerta padrao de link down da
    # eth1 pelo novo trigger principal.
    # Os itens SNMP continuam habilitados.
    for host in ["r-matriz", "r-filial"]:
        macro(host, '{$IFCONTROL:"eth1"}', "0")

    # Desativa somente triggers herdados de
    # ICMP e disponibilidade SNMP na filial.
    # Os novos triggers CP assumem essa funcao.
    for host in [
        "r-filial",
        "filial-gateway",
        "cliente-carga",
    ]:
        encontrados = api("trigger.get", {
            "hostids": [HOSTS[host]["hostid"]],
            "output": [
                "triggerid", "description",
                "templateid", "status", "flags"
            ],
            "selectItems": ["key_"],
            "filter": {"status": 0},
        })

        for t in encontrados:
            if t["templateid"] == "0":
                continue

            if t["description"].startswith("CP:"):
                continue

            if t["flags"] != "0":
                continue

            chaves = [
                i["key_"] for i in t["items"]
            ]

            duplicado = any(
                k.startswith("icmpping")
                or k == "zabbix[host,snmp,available]"
                for k in chaves
            )

            if duplicado:
                api("trigger.update", {
                    "triggerid": t["triggerid"],
                    "status": 1,
                })

                print(
                    "Trigger padrao desativado:",
                    host,
                    t["description"],
                )


def exportar():
    pasta = (
        Path(__file__).resolve().parent.parent
        / "templates"
    )

    pasta.mkdir(exist_ok=True)

    dados = api("configuration.export", {
        "format": "yaml",
        "options": {
            "hosts": [
                h["hostid"]
                for h in HOSTS.values()
            ],
        },
    })

    destino = pasta / "hosts-cafeplanalto.yaml"

    destino.write_text(
        dados, encoding="utf-8"
    )

    print(f"Configuracao exportada: {destino}")


def main():
    global TOKEN

    senha = getpass.getpass(
        "Senha do Admin do Zabbix: "
    )

    TOKEN = api("user.login", {
        "username": "Admin",
        "password": senha,
    })

    del senha

    try:
        carregar_hosts()

        criar_cenario()

        raiz = monitorar_wan()

        monitorar_trafego_wan()

        monitorar_filial(raiz)

        hosts_down = monitorar_servidores()

        monitorar_servicos(hosts_down)

        monitorar_cenario()

        evitar_alertas_duplicados()

        exportar()

        print("Provisionamento concluido.")

    finally:
        api("user.logout", [])
        TOKEN = None


if __name__ == "__main__":
    main()
