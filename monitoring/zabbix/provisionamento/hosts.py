#!/usr/bin/env python3

import json
import getpass
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:8081/api_jsonrpc.php"

TOKEN = None


def api(method, params):
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "id": 1,
    }

    headers = {
        "Content-Type": "application/json-rpc",
    }

    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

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


def grupo(nome):
    grupos = api("hostgroup.get", {
        "filter": {"name": [nome]},
        "output": ["groupid"],
    })

    if grupos:
        return grupos[0]["groupid"]

    resultado = api("hostgroup.create", {
        "name": nome,
    })

    return resultado["groupids"][0]


def template(nome):
    templates = api("template.get", {
        "filter": {"name": [nome]},
        "output": ["templateid", "name"],
    })

    if len(templates) != 1:
        raise RuntimeError(
            f"Template nao encontrado ou ambiguo: {nome}"
        )

    return templates[0]["templateid"]


def criar_host(
    nome,
    ip,
    grupo_id,
    templates,
    snmp=False,
    macros=None,
):
    existentes = api("host.get", {
        "filter": {"host": [nome]},
        "output": ["hostid"],
    })

    if existentes:
        print(f"Ja cadastrado: {nome}")
        return existentes[0]["hostid"]

    interface = {
        "type": 2 if snmp else 1,
        "main": 1,
        "useip": 1,
        "ip": ip,
        "dns": "",
        "port": "161" if snmp else "10050",
    }

    if snmp:
        interface["details"] = {
            "version": 2,
            "bulk": 1,
            "community": "{$SNMP_COMMUNITY}",
        }

    dados = {
        "host": nome,
        "groups": [{"groupid": grupo_id}],
        "interfaces": [interface],
        "templates": [
            {"templateid": tid}
            for tid in templates
        ],
    }

    if macros:
        dados["macros"] = [
            {"macro": chave, "value": valor}
            for chave, valor in macros.items()
        ]

    resultado = api("host.create", dados)

    print(f"Criado: {nome} - {ip}")

    return resultado["hostids"][0]


def main():
    global TOKEN

    senha = getpass.getpass("Senha do Admin do Zabbix: ")

    TOKEN = api("user.login", {
        "username": "Admin",
        "password": senha,
    })

    del senha

    try:
        grupo_id = grupo("Cafe Planalto")

        linux = template("Linux by Zabbix agent")
        nginx = template("Nginx by Zabbix agent")
        postgres = template("PostgreSQL by Zabbix agent 2")
        rede = template("Network Generic Device by SNMP")
        icmp = template("ICMP Ping")

        hosts = []

        hosts.append(criar_host(
            "dns", "172.20.10.10",
            grupo_id, [linux],
        ))

        hosts.append(criar_host(
            "web", "172.20.10.20",
            grupo_id, [linux, nginx],
            macros={
                "{$NGINX.STUB_STATUS.HOST}":
                    "172.20.10.20",
                "{$NGINX.STUB_STATUS.PORT}": "80",
                "{$NGINX.STUB_STATUS.PATH}":
                    "nginx_status",
            },
        ))

        hosts.append(criar_host(
            "api", "172.20.10.21",
            grupo_id, [linux],
        ))

        hosts.append(criar_host(
            "db", "172.20.10.22",
            grupo_id, [linux, postgres],
            macros={
                "{$PG.CONNSTRING.AGENT2}":
                    "tcp://172.20.10.22:5432",
                "{$PG.USER}": "zbx_monitor",
                "{$PG.PASSWORD}": "lab-pg-monitor-only",
                "{$PG.DATABASE}": "cafeplanalto",
            },
        ))

        snmp_macros = {
            "{$SNMP_COMMUNITY}": "cafeplanalto-ro",
            "{$NET.IF.IFNAME.MATCHES}": "^eth[123]$",
            "{$NET.IF.IFADMINSTATUS.NOT_MATCHES}": "^$",
        }

        hosts.append(criar_host(
            "r-matriz", "172.20.99.1",
            grupo_id, [rede],
            snmp=True,
            macros=snmp_macros,
        ))

        hosts.append(criar_host(
            "r-filial", "10.0.0.2",
            grupo_id, [rede],
            snmp=True,
            macros=snmp_macros,
        ))

        for nome, ip in [
            ("wan-matriz", "10.0.0.1"),
            ("filial-gateway", "172.20.20.1"),
            ("cliente-carga", "172.20.20.20"),
        ]:
            hosts.append(criar_host(
                nome, ip, grupo_id, [icmp],
            ))

        pasta = Path(__file__).resolve().parent.parent
        pasta = pasta / "templates"
        pasta.mkdir(exist_ok=True)

        export_hosts = api("configuration.export", {
            "format": "yaml",
            "options": {
                "hosts": hosts,
                "host_groups": [grupo_id],
            },
        })

        (pasta / "hosts-cafeplanalto.yaml").write_text(
            export_hosts, encoding="utf-8"
        )

        export_templates = api("configuration.export", {
            "format": "yaml",
            "options": {
                "templates": [
                    linux, nginx, postgres, rede, icmp
                ],
            },
        })

        (pasta / "templates-cafeplanalto.yaml").write_text(
            export_templates, encoding="utf-8"
        )

        print("Provisionamento concluido.")
        print("Hosts e templates exportados.")

    finally:
        api("user.logout", [])
        TOKEN = None


if __name__ == "__main__":
    main()
