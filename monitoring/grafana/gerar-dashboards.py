import json
from pathlib import Path

BASE = Path(__file__).resolve().parent / "dashboards"
BASE.mkdir(parents=True, exist_ok=True)

PROM = {"type": "prometheus", "uid": "prometheus"}
LOKI = {"type": "loki", "uid": "loki"}


def painel(titulo, expr, unidade="short", legenda="",
           tipo="timeseries", fonte=PROM, minimo=None,
           maximo=None, thresholds=None):
    defaults = {"unit": unidade}

    if minimo is not None:
        defaults["min"] = minimo
    if maximo is not None:
        defaults["max"] = maximo
    if thresholds:
        defaults["thresholds"] = {
            "mode": "absolute",
            "steps": thresholds
        }

    p = {
        "title": titulo,
        "type": tipo,
        "datasource": fonte,
        "fieldConfig": {
            "defaults": defaults,
            "overrides": []
        },
        "targets": [{
            "refId": "A",
            "datasource": fonte,
            "expr": expr,
            "legendFormat": legenda
        }],
        "options": {}
    }

    if tipo == "stat":
        p["options"] = {
            "reduceOptions": {
                "calcs": ["lastNotNull"],
                "values": False
            },
            "colorMode": "value",
            "graphMode": "area"
        }

    return p


def salvar(uid, titulo, paineis):
    y = 0
    x = 0

    for i, p in enumerate(paineis, 1):
        w = 24 if p["type"] == "logs" else 12

        if x + w > 24:
            x = 0
            y += 9

        p["id"] = i
        p["gridPos"] = {
            "x": x, "y": y, "w": w, "h": 9
        }

        x += w

    dashboard = {
        "uid": uid,
        "title": titulo,
        "schemaVersion": 39,
        "version": 1,
        "timezone": "America/Bahia",
        "refresh": "15s",
        "time": {"from": "now-15m", "to": "now"},
        "tags": ["cafeplanalto"],
        "panels": paineis
    }

    (BASE / f"{uid}.json").write_text(
        json.dumps(dashboard, ensure_ascii=False, indent=2)
        + "\n"
    )

    print(f"Criado: {uid}.json")


salvar("cp-use", "01 - USE | Infraestrutura", [
    painel("CPU dos containers",
           '100 * sum by(name) (rate(container_cpu_usage_seconds_total{name=~"clab-cafeplanalto-.*"}[1m]))',
           "percent", "{{name}}"),

    painel("Memoria dos containers",
           'container_memory_working_set_bytes{name=~"clab-cafeplanalto-.*"}',
           "bytes", "{{name}}"),

    painel("CPU do sistema compartilhado",
           '100 * (1 - avg(rate(node_cpu_seconds_total{job="node",servidor="api",mode="idle"}[2m])))',
           "percent"),

    painel("Memoria do sistema compartilhado",
           '100 * (1 - node_memory_MemAvailable_bytes{servidor="api"} / node_memory_MemTotal_bytes{servidor="api"})',
           "percent"),

    painel("Saturacao - carga do sistema",
           'node_load1{servidor="api"}',
           "short"),

    painel("Utilizacao dos sistemas de arquivos",
           '100 * (1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})',
           "percent", "{{servidor}}"),

    painel("Erros de rede RX por segundo",
           'sum by(servidor) (rate(node_network_receive_errs_total{device="eth1"}[1m]))',
           "short", "{{servidor}}"),

    painel("Erros de rede TX por segundo",
           'sum by(servidor) (rate(node_network_transmit_errs_total{device="eth1"}[1m]))',
           "short", "{{servidor}}"),

    painel("Latencia ICMP atraves da WAN",
           'probe_duration_seconds{job="blackbox_icmp"}',
           "s", "{{instance}}"),

    painel("Disponibilidade dos alvos",
           'up',
           "short", "{{job}} - {{instance}}")
])


erros = painel(
    "Taxa de erros HTTP 5xx (%)",
    '100 * ((sum(rate(http_requests_total{rota=~"/produtos|/pedidos",status=~"5.."}[1m])) or vector(0)) / clamp_min(sum(rate(http_requests_total{rota=~"/produtos|/pedidos"}[1m])),0.001))',
    "percent"
)

link_logs = {
    "title": "Investigar erros nos logs",
    "url": "/d/cp-logs/logs?from=${__from}&to=${__to}",
    "targetBlank": False
}

erros["links"] = [link_logs]
erros["fieldConfig"]["defaults"]["links"] = [link_logs]


salvar("cp-red", "02 - RED | Aplicacao", [
    painel("Requisicoes por segundo",
           'sum by(rota) (rate(http_requests_total{rota=~"/produtos|/pedidos"}[1m]))',
           "reqps", "{{rota}}"),

    erros,

    painel("Latencia p95",
           'histogram_quantile(0.95,sum by(le,rota)(rate(http_request_duration_seconds_bucket{rota=~"/produtos|/pedidos"}[1m])))',
           "s", "{{rota}}"),

    painel("Latencia p99",
           'histogram_quantile(0.99,sum by(le,rota)(rate(http_request_duration_seconds_bucket{rota=~"/produtos|/pedidos"}[1m])))',
           "s", "{{rota}}"),

    painel("Respostas por status HTTP",
           'sum by(status)(rate(http_requests_total{rota=~"/produtos|/pedidos"}[1m]))',
           "reqps", "{{status}}"),

    painel("Sondagens externas HTTP",
           'probe_success{job="blackbox_http"}',
           "short", "{{instance}}")
])


salvar("cp-negocio", "03 - Negocio | Loja", [
    painel("Pedidos criados - processo atual",
           'pedidos_criados_total',
           "short", tipo="stat"),

    painel("Faturamento - processo atual",
           'pedidos_valor_reais_total',
           "currencyBRL", tipo="stat"),

    painel("Pedidos por minuto",
           'rate(pedidos_criados_total[1m])*60',
           "short"),

    painel("Faturamento por minuto",
           'rate(pedidos_valor_reais_total[1m])*60',
           "currencyBRL"),

    painel("Conexoes em uso no pool",
           'db_pool_conexoes_em_uso',
           "short"),

    painel("Disponibilidade do banco",
           'pg_up',
           "short", tipo="stat")
])


disp = 'avg_over_time(cp:sli_disponibilidade[7d])'

lat = (
    '(sum(increase(http_request_duration_seconds_bucket'
    '{rota=~"/produtos|/pedidos",le="0.3"}[7d]))'
    '/sum(increase(http_request_duration_seconds_count'
    '{rota=~"/produtos|/pedidos"}[7d])))'
)


def limites(objetivo):
    return [
        {"color": "red", "value": None},
        {"color": "green", "value": objetivo}
    ]


salvar("cp-slo", "04 - SLO e Error Budget", [
    painel("Disponibilidade - objetivo 99,5%",
           f"100 * ({disp})",
           "percent", tipo="stat",
           thresholds=limites(99.5)),

    painel("Requisicoes ate 300 ms - objetivo 95%",
           f"100 * {lat}",
           "percent", tipo="stat",
           thresholds=limites(95)),

    painel("Error budget restante - disponibilidade",
           f"100 * (1 - (1 - ({disp})) / 0.005)",
           "percent", tipo="stat",
           thresholds=limites(0)),

    painel("Error budget restante - latencia",
           f"100 * (1 - (1 - {lat}) / 0.05)",
           "percent", tipo="stat",
           thresholds=limites(0)),

    painel("Latencia p95 - segundos",
           'histogram_quantile(0.95,sum by(le)(rate(http_request_duration_seconds_bucket{rota=~"/produtos|/pedidos"}[1m])))',
           "s"),

    painel("Historico de disponibilidade",
           "cp:sli_disponibilidade",
           "short")
])


salvar("cp-logs", "05 - Logs | Investigacao", [
    painel("Erros da API",
           '{servico="api"} | json | nivel="ERROR"',
           tipo="logs", fonte=LOKI),

    painel("Logs dos servicos",
           '{servico=~"api|web|db|dns|cliente-carga"}',
           tipo="logs", fonte=LOKI)
])
