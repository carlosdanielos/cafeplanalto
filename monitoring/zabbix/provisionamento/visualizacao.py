#!/usr/bin/env python3

import argparse
import json
import getpass
import urllib.request
from pathlib import Path


API_URL = "http://127.0.0.1:8081/api_jsonrpc.php"

BASE = Path(__file__).resolve().parent.parent
TEMPLATES = BASE / "templates"

TOKEN = None

MAPA = "Cafe Planalto - Topologia"
DASHBOARD = "Cafe Planalto - Infraestrutura"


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
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=120) as response:
        resultado = json.load(response)

    if "error" in resultado:
        erro = resultado["error"]

        raise RuntimeError(
            f"{method}: {erro.get('message')} "
            f"{erro.get('data', '')}"
        )

    return resultado["result"]


def importar(arquivo, regras):
    caminho = TEMPLATES / arquivo

    if not caminho.is_file():
        raise FileNotFoundError(caminho)

    print(f"Importando: {arquivo}")

    resultado = api("configuration.import", {
        "format": "yaml",
        "source": caminho.read_text(encoding="utf-8"),
        "rules": regras,
    })

    if resultado is not True:
        raise RuntimeError(
            f"Importacao nao confirmada: {arquivo}"
        )

    print(f"Importacao concluida: {arquivo}")


def provisionar_mapa(atualizar):
    importar(
        "mapa-cafeplanalto.yaml",
        {
            "images": {
                "createMissing": True,
                "updateExisting": False,
            },
            "maps": {
                "createMissing": True,
                "updateExisting": atualizar,
            },
        },
    )


def provisionar_dashboard(atualizar):
    importar(
        "dashboard-cafeplanalto.yaml",
        {
            "dashboards": {
                "createMissing": True,
                "updateExisting": atualizar,
            },
        },
    )


def verificar():
    mapas = api("map.get", {
        "output": ["sysmapid", "name"],
        "filter": {"name": MAPA},
    })

    dashboards = api("dashboard.get", {
        "output": ["dashboardid", "name"],
        "filter": {"name": DASHBOARD},
        "selectPages": "extend",
    })

    print("\n===== MAPAS =====")

    for mapa in mapas:
        print(
            f"ID: {mapa['sysmapid']} | "
            f"Nome: {mapa['name']}"
        )

    print("\n===== DASHBOARDS =====")

    for dashboard in dashboards:
        print(
            f"ID: {dashboard['dashboardid']} | "
            f"Nome: {dashboard['name']}"
        )

        for pagina in dashboard.get("pages", []):
            widgets = pagina.get("widgets", [])

            print(
                f"  Pagina: {pagina['name']} | "
                f"Widgets: {len(widgets)}"
            )

    print(f"\nTotal de mapas: {len(mapas)}")
    print(f"Total de dashboards: {len(dashboards)}")

    if len(mapas) != 1 or len(dashboards) != 1:
        raise RuntimeError(
            "Quantidade inesperada de mapas ou dashboards."
        )

    paginas = {
        pagina["name"]
        for pagina in dashboards[0].get("pages", [])
    }

    esperadas = {
        "Rede e Disponibilidade",
        "Servidores e Aplicacao",
    }

    if paginas != esperadas:
        raise RuntimeError(
            "Paginas do dashboard diferentes das esperadas."
        )

    print("Verificacao concluida com sucesso.")


def main():
    global TOKEN

    parser = argparse.ArgumentParser(
        description="Provisionamento visual do Cafe Planalto"
    )

    parser.add_argument(
        "--atualizar",
        action="store_true",
        help="Sobrescrever mapa e dashboard existentes",
    )

    parser.add_argument(
        "--verificar",
        action="store_true",
        help="Somente consultar as configuracoes existentes",
    )

    args = parser.parse_args()

    versao = api("apiinfo.version", {})
    print(f"Versao da API: {versao}")

    senha = getpass.getpass("Senha do Admin do Zabbix: ")

    TOKEN = api("user.login", {
        "username": "Admin",
        "password": senha,
    })

    del senha

    try:
        if not args.verificar:
            provisionar_mapa(args.atualizar)
            provisionar_dashboard(args.atualizar)

        verificar()

    finally:
        api("user.logout", [])
        TOKEN = None


if __name__ == "__main__":
    main()
