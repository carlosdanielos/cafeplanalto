#!/usr/bin/env python3

import argparse
import getpass
import visualizacao as cliente


POLITICA = {
    "hk_events_mode": 1,
    "hk_events_trigger": "90d",
    "hk_history_mode": 1,
    "hk_history_global": 1,
    "hk_history": "7d",
    "hk_trends_mode": 1,
    "hk_trends_global": 1,
    "hk_trends": "30d",
}


def consultar():
    return cliente.api("housekeeping.get", {
        "output": list(POLITICA.keys()),
    })


def diferencas(atual):
    return {
        chave: esperado
        for chave, esperado in POLITICA.items()
        if str(atual.get(chave)) != str(esperado)
    }


def exibir(atual):
    print("\n===== POLITICA DE RETENCAO =====\n")

    for chave, esperado in POLITICA.items():
        valor = atual.get(chave)

        status = (
            "OK"
            if str(valor) == str(esperado)
            else "DIVERGENTE"
        )

        print(
            f"{chave:25} "
            f"atual={str(valor):6} "
            f"esperado={str(esperado):6} "
            f"[{status}]"
        )


def provisionar():
    atual = consultar()
    alteracoes = diferencas(atual)

    if not alteracoes:
        print("Politica de retencao ja configurada.")
        print("Nenhuma alteracao necessaria.")
        return

    print("\nAplicando configuracoes de retencao...")

    resultado = cliente.api(
        "housekeeping.update",
        alteracoes,
    )

    print(f"Parametros atualizados: {resultado}")


def verificar():
    atual = consultar()

    exibir(atual)

    if diferencas(atual):
        raise RuntimeError(
            "Politica de retencao divergente."
        )

    print("\nPolitica de retencao validada.")


def main():
    parser = argparse.ArgumentParser(
        description="Politica de retencao do Cafe Planalto"
    )

    parser.add_argument(
        "--verificar",
        action="store_true",
        help="Somente consultar a configuracao",
    )

    args = parser.parse_args()

    versao = cliente.api("apiinfo.version", {})
    print(f"Versao da API: {versao}")

    senha = getpass.getpass(
        "Senha do Admin do Zabbix: "
    )

    cliente.TOKEN = cliente.api("user.login", {
        "username": "Admin",
        "password": senha,
    })

    del senha

    try:
        if not args.verificar:
            provisionar()

        verificar()

    finally:
        try:
            cliente.api("user.logout", [])
        finally:
            cliente.TOKEN = None


if __name__ == "__main__":
    main()
