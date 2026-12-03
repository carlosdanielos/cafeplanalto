#!/usr/bin/env python3

import argparse
import getpass
import re
import visualizacao as cliente


GRUPO_HOSTS = "Cafe Planalto"
GRUPO_USUARIOS = "CP Notificacoes"
USUARIO = "cp-notificacoes"
ACAO = "CP - Alertas Telegram"
MEDIA = "Telegram"
PERIODO = "1-7,00:00-24:00"
SEVERIDADES = 60

SOMENTE_VERIFICAR = False


ASSUNTO_PROBLEMA = "🚨 PROBLEMA | Cafe Planalto"

MENSAGEM_PROBLEMA = """<b>Alerta de monitoramento</b>

<b>Problema:</b> {EVENT.NAME}
<b>Host:</b> {HOST.NAME}
<b>Severidade:</b> {EVENT.SEVERITY}
<b>Data:</b> {EVENT.DATE}
<b>Hora:</b> {EVENT.TIME}
<b>Estado:</b> {EVENT.STATUS}
<b>ID do evento:</b> {EVENT.ID}

Verifique o dashboard do Cafe Planalto."""


ASSUNTO_RECUPERACAO = "✅ RECUPERADO | Cafe Planalto"

MENSAGEM_RECUPERACAO = """<b>Problema resolvido</b>

<b>Problema:</b> {EVENT.NAME}
<b>Host:</b> {HOST.NAME}
<b>Severidade original:</b> {EVENT.SEVERITY}
<b>Inicio:</b> {EVENT.DATE} {EVENT.TIME}
<b>Recuperacao:</b> {EVENT.RECOVERY.DATE} {EVENT.RECOVERY.TIME}
<b>Duracao:</b> {EVENT.DURATION}
<b>ID do evento:</b> {EVENT.ID}

O problema monitorado retornou ao estado normal."""


def api(method, params):
    try:
        return cliente.api(method, params)
    except Exception:
        raise RuntimeError(
            f"Falha na chamada {method}. "
            "Detalhes omitidos para proteger credenciais."
        ) from None


def exigir(condicao, mensagem):
    if not condicao:
        raise RuntimeError(mensagem)


def buscar(method, campo, valor, **extras):
    resultado = api(method, {
        "output": "extend",
        "filter": {campo: [valor]},
        **extras,
    })

    exigir(
        len(resultado) <= 1,
        f"Objetos duplicados: {method} / {valor}"
    )

    return resultado[0] if resultado else None


def permitir_criacao(nome):
    exigir(
        not SOMENTE_VERIFICAR,
        f"Configuracao ausente ou incompleta: {nome}"
    )


def token_valido(valor):
    return bool(re.fullmatch(
        r"[0-9]+:[A-Za-z0-9_-]{20,}",
        valor
    ))


def provisionar_media():
    media = buscar(
        "mediatype.get", "name", MEDIA,
        output=[
            "mediatypeid", "name",
            "type", "status", "parameters"
        ],
    )

    exigir(media is not None, "Media Telegram ausente.")
    exigir(str(media["type"]) == "4", "Media nao e webhook.")

    parametros = {
        p["name"]: p["value"]
        for p in media["parameters"]
    }

    exigir(
        "api_token" in parametros,
        "Parametro api_token ausente."
    )

    alterado = False

    if not token_valido(parametros["api_token"]):
        permitir_criacao("Token Telegram")

        token = getpass.getpass("Token do bot Telegram: ")

        exigir(
            token_valido(token),
            "Formato de token invalido."
        )

        parametros["api_token"] = token
        del token
        alterado = True

    esperados = {
        "api_parse_mode": "html",
        "api_chat_id": "{ALERT.SENDTO}",
    }

    for chave, valor in esperados.items():
        if parametros.get(chave) != valor:
            permitir_criacao(chave)
            parametros[chave] = valor
            alterado = True

    if str(media["status"]) != "0":
        permitir_criacao("Habilitacao do Telegram")
        alterado = True

    if alterado:
        api("mediatype.update", {
            "mediatypeid": media["mediatypeid"],
            "status": 0,
            "parameters": [
                {"name": nome, "value": valor}
                for nome, valor in parametros.items()
            ],
        })

        print("Media Telegram atualizada.")
    else:
        print("Media Telegram preservada.")

    return media["mediatypeid"]


def localizar_grupo_hosts():
    grupo = buscar(
        "hostgroup.get", "name", GRUPO_HOSTS
    )

    exigir(
        grupo is not None,
        "Grupo de hosts Cafe Planalto ausente."
    )

    print("Grupo de hosts localizado.")

    return grupo["groupid"]


def provisionar_grupo(groupid):
    grupo = buscar(
        "usergroup.get",
        "name",
        GRUPO_USUARIOS,
        selectHostGroupRights="extend",
    )

    if grupo is None:
        permitir_criacao(GRUPO_USUARIOS)

        resultado = api("usergroup.create", {
            "name": GRUPO_USUARIOS,
            "users_status": 0,
            "gui_access": 0,
            "hostgroup_rights": [
                {
                    "id": groupid,
                    "permission": 2,
                }
            ],
        })

        print("Grupo de usuarios criado.")

        return resultado["usrgrpids"][0]

    permissoes = grupo["hostgroup_rights"]

    exigir(
        any(
            str(p["id"]) == str(groupid)
            and str(p["permission"]) == "2"
            for p in permissoes
        ),
        "Permissao de leitura divergente."
    )

    exigir(
        str(grupo["users_status"]) == "0",
        "Grupo de usuarios desabilitado."
    )

    print("Grupo de usuarios preservado.")

    return grupo["usrgrpid"]


def provisionar_usuario(usrgrpid, mediatypeid):
    role = buscar("role.get", "name", "User role")

    exigir(role is not None, "User role ausente.")

    usuario = buscar(
        "user.get", "username", USUARIO,
        selectUsrgrps=["usrgrpid"],
        selectMedias="extend",
    )

    if usuario is None:
        permitir_criacao(USUARIO)

        chat_id = getpass.getpass("Chat ID do Telegram: ")

        exigir(
            bool(re.fullmatch(r"-?[0-9]+", chat_id)),
            "Chat ID invalido."
        )

        senha = getpass.getpass(
            "Nova senha do destinatario: "
        )

        confirmar = getpass.getpass(
            "Repita a senha: "
        )

        exigir(
            senha == confirmar and len(senha) >= 12,
            "Senhas diferentes ou muito curtas."
        )

        resultado = api("user.create", {
            "username": USUARIO,
            "name": "Cafe Planalto",
            "surname": "Monitoramento",
            "passwd": senha,
            "roleid": role["roleid"],
            "timezone": "America/Bahia",
            "usrgrps": [
                {"usrgrpid": usrgrpid}
            ],
            "medias": [
                {
                    "mediatypeid": mediatypeid,
                    "sendto": chat_id,
                    "active": 0,
                    "severity": SEVERIDADES,
                    "period": PERIODO,
                }
            ],
        })

        del senha, confirmar, chat_id

        print("Usuario destinatario criado.")

        return resultado["userids"][0]

    exigir(
        str(usuario["roleid"]) == str(role["roleid"]),
        "Funcao do destinatario divergente."
    )

    exigir(
        any(
            str(g["usrgrpid"]) == str(usrgrpid)
            for g in usuario["usrgrps"]
        ),
        "Grupo do destinatario divergente."
    )

    medias = [
        m for m in usuario["medias"]
        if str(m["mediatypeid"]) == str(mediatypeid)
    ]

    exigir(
        len(medias) == 1,
        "Quantidade inesperada de medias Telegram."
    )

    media = medias[0]

    exigir(
        str(media["active"]) == "0"
        and str(media["severity"]) == str(SEVERIDADES)
        and media["period"] == PERIODO
        and bool(media["sendto"]),
        "Configuracao da media do usuario divergente."
    )

    print("Usuario e destinatario preservados.")

    if usuario["timezone"] != "America/Bahia":
        permitir_criacao("Fuso horario do destinatario")

        api("user.update", {
            "userid": usuario["userid"],
            "timezone": "America/Bahia",
        })

        print("Fuso horario atualizado: America/Bahia.")
    else:
        print("Fuso horario validado: America/Bahia.")

    return usuario["userid"]


def provisionar_acao(groupid, userid, mediatypeid):
    condicoes = [
        {
            "conditiontype": 0,
            "operator": 0,
            "value": groupid,
        },
        {
            "conditiontype": 3,
            "operator": 2,
            "value": "CP:",
        },
        {
            "conditiontype": 4,
            "operator": 5,
            "value": "2",
        },
    ]

    acao = buscar(
        "action.get", "name", ACAO,
        selectFilter="extend",
        selectOperations="extend",
        selectRecoveryOperations="extend",
        selectUpdateOperations="extend",
    )

    if acao is None:
        permitir_criacao(ACAO)

        api("action.create", {
            "name": ACAO,
            "eventsource": 0,
            "status": 0,
            "esc_period": "1h",
            "pause_symptoms": 1,
            "pause_suppressed": 1,
            "notify_if_canceled": 1,
            "filter": {
                "evaltype": 1,
                "conditions": condicoes,
            },
            "operations": [
                {
                    "operationtype": 0,
                    "esc_step_from": 1,
                    "esc_step_to": 1,
                    "esc_period": "0",
                    "opmessage_usr": [
                        {"userid": userid}
                    ],
                    "opmessage": {
                        "default_msg": 0,
                        "mediatypeid": mediatypeid,
                        "subject": ASSUNTO_PROBLEMA,
                        "message": MENSAGEM_PROBLEMA,
                    },
                }
            ],
            "recovery_operations": [
                {
                    "operationtype": 11,
                    "opmessage": {
                        "default_msg": 0,
                        "subject": ASSUNTO_RECUPERACAO,
                        "message": MENSAGEM_RECUPERACAO,
                    },
                }
            ],
            "update_operations": [],
        })

        print("Acao Telegram criada.")
        return

    def normalizar(lista):
        return {
            (
                str(c["conditiontype"]),
                str(c["operator"]),
                str(c["value"]),
            )
            for c in lista
        }

    exigir(
        str(acao["status"]) == "0"
        and str(acao["eventsource"]) == "0",
        "Acao desabilitada ou tipo divergente."
    )

    exigir(
        str(acao["filter"]["evaltype"]) == "1"
        and normalizar(acao["filter"]["conditions"])
        == normalizar(condicoes),
        "Condicoes da acao divergentes."
    )

    operacoes = acao["operations"]
    recuperacoes = acao["recovery_operations"]

    exigir(
        len(operacoes) == 1
        and len(recuperacoes) == 1,
        "Quantidade de operacoes divergente."
    )

    op = operacoes[0]

    exigir(
        str(op["operationtype"]) == "0"
        and str(op["esc_step_from"]) == "1"
        and str(op["esc_step_to"]) == "1"
        and str(op["opmessage"]["mediatypeid"])
        == str(mediatypeid)
        and any(
            str(u["userid"]) == str(userid)
            for u in op["opmessage_usr"]
        ),
        "Operacao de problema divergente."
    )

    exigir(
        str(recuperacoes[0]["operationtype"]) == "11",
        "Operacao de recuperacao divergente."
    )

    exigir(
        not acao["update_operations"],
        "Operacoes de atualizacao inesperadas."
    )

    print("Acao Telegram preservada.")
    print("Condicoes e operacoes principais validadas.")


def main():
    global SOMENTE_VERIFICAR

    parser = argparse.ArgumentParser(
        description="Notificacoes do Cafe Planalto"
    )

    parser.add_argument(
        "--verificar",
        action="store_true",
        help="Somente consultar a configuracao",
    )

    args = parser.parse_args()

    SOMENTE_VERIFICAR = args.verificar

    print(
        "Versao da API:",
        api("apiinfo.version", {})
    )

    senha = getpass.getpass(
        "Senha do Admin do Zabbix: "
    )

    cliente.TOKEN = api("user.login", {
        "username": "Admin",
        "password": senha,
    })

    del senha

    try:
        groupid = localizar_grupo_hosts()
        mediatypeid = provisionar_media()
        usrgrpid = provisionar_grupo(groupid)

        userid = provisionar_usuario(
            usrgrpid, mediatypeid
        )

        provisionar_acao(
            groupid, userid, mediatypeid
        )

        print("\nNotificacoes Telegram validadas.")

    finally:
        try:
            api("user.logout", [])
        finally:
            cliente.TOKEN = None


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as erro:
        raise SystemExit(f"ERRO: {erro}")
