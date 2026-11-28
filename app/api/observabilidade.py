import asyncio
import json
import random
import time

from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)


# Metricas HTTP
HTTP_REQUESTS = Counter(
    "http_requests_total",
    "Total de requisicoes HTTP",
    ["rota", "metodo", "status"],
)

HTTP_DURATION = Histogram(
    "http_request_duration_seconds",
    "Duracao das requisicoes HTTP em segundos",
    ["rota"],
    buckets=(
        0.005, 0.01, 0.025, 0.05,
        0.1, 0.2, 0.3, 0.5,
        0.8, 1, 2, 3, 5, 10,
    ),
)


# Metricas de negocio
PEDIDOS_CRIADOS = Counter(
    "pedidos_criados_total",
    "Total de pedidos criados com sucesso",
)

PEDIDOS_VALOR = Counter(
    "pedidos_valor_reais_total",
    "Valor acumulado dos pedidos em reais",
)


# Metricas do banco
DB_POOL_EM_USO = Gauge(
    "db_pool_conexoes_em_uso",
    "Conexoes do pool atualmente utilizadas",
)


# Configuracao das falhas artificiais
caos = {
    "latencia_ms": 0,
    "taxa_erro": 0.0,
}


ROTAS_CONHECIDAS = {
    "/produtos",
    "/pedidos",
    "/health",
    "/metrics",
    "/admin/caos",
    "/docs",
    "/openapi.json",
}

ROTAS_NEGOCIO = {
    "/produtos",
    "/pedidos",
}


class ConfigCaos(BaseModel):
    latencia_ms: int | None = Field(
        default=None, ge=0, le=5000
    )

    taxa_erro: float | None = Field(
        default=None, ge=0, le=1
    )


def log_json(
    nivel,
    rota,
    metodo,
    status,
    duracao_ms,
    mensagem,
    erro=None,
):
    registro = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "nivel": nivel,
        "rota": rota,
        "metodo": metodo,
        "status": status,
        "duracao_ms": round(duracao_ms, 3),
        "trace_id": None,
        "mensagem": mensagem,
        "erro": erro,
    }

    print(
        json.dumps(registro, ensure_ascii=False),
        flush=True,
    )


async def middleware_observabilidade(
    request: Request,
    call_next,
):
    inicio = time.perf_counter()

    caminho = request.url.path

    # Evita labels com cardinalidade ilimitada
    rota = (
        caminho
        if caminho in ROTAS_CONHECIDAS
        else "outra"
    )

    metodo = request.method
    if metodo not in {
        "GET", "POST", "PUT", "PATCH",
        "DELETE", "HEAD", "OPTIONS",
    }:
        metodo = "OTHER"

    request.state.erro = None
    mensagem = "Requisicao processada"

    try:
        # Falhas aplicadas somente nas rotas de negocio
        if caminho in ROTAS_NEGOCIO:
            latencia = caos["latencia_ms"]
            taxa = caos["taxa_erro"]

            if latencia > 0:
                await asyncio.sleep(latencia / 1000)

            if random.random() < taxa:
                mensagem = "Erro artificial injetado"

                request.state.erro = "caos_http_500"

                response = JSONResponse(
                    status_code=500,
                    content={
                        "detail": "Erro artificial injetado"
                    },
                )
            else:
                response = await call_next(request)

        else:
            response = await call_next(request)

    except Exception as exc:
        request.state.erro = type(exc).__name__

        mensagem = "Erro interno nao tratado"

        response = JSONResponse(
            status_code=500,
            content={"detail": "Erro interno"},
        )

    duracao = time.perf_counter() - inicio
    status = response.status_code

    # Nao contabiliza a propria coleta de metricas
    if caminho != "/metrics":
        HTTP_REQUESTS.labels(
            rota=rota,
            metodo=metodo,
            status=str(status),
        ).inc()

        HTTP_DURATION.labels(
            rota=rota,
        ).observe(duracao)

        if status >= 500:
            nivel = "ERROR"
        elif status >= 400:
            nivel = "WARNING"
        else:
            nivel = "INFO"

        log_json(
            nivel=nivel,
            rota=rota,
            metodo=metodo,
            status=status,
            duracao_ms=duracao * 1000,
            mensagem=mensagem,
            erro=request.state.erro,
        )

    return response


async def metrics():
    return Response(
        content=generate_latest(),
        headers={
            "Content-Type": CONTENT_TYPE_LATEST
        },
    )


async def configurar_caos(config: ConfigCaos):
    alteracoes = config.model_dump(exclude_none=True)

    caos.update(alteracoes)

    return {
        "status": "ok",
        "caos": dict(caos),
    }


def instalar_observabilidade(app: FastAPI):
    app.middleware("http")(
        middleware_observabilidade
    )

    app.add_api_route(
        "/metrics",
        metrics,
        methods=["GET"],
    )

    app.add_api_route(
        "/admin/caos",
        configurar_caos,
        methods=["POST"],
    )
