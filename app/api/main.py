import os
import logging
from contextlib import asynccontextmanager, contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


logger = logging.getLogger("uvicorn.error")


# Pool de conexoes com o PostgreSQL
pool = ConnectionPool(
    conninfo="",
    kwargs={
        "host": os.getenv("DB_HOST", "172.20.10.22"),
        "port": 5432,
        "dbname": os.getenv("DB_NAME", "cafeplanalto"),
        "user": os.getenv("DB_USER", "loja_app"),
        "password": os.environ["DB_PASSWORD"],
        "connect_timeout": 3,
        "options": "-c statement_timeout=3000",
        "row_factory": dict_row,
    },
    min_size=1,
    max_size=5,
    timeout=3,
    open=False,
    check=ConnectionPool.check_connection,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open(wait=False)
    yield
    pool.close()


app = FastAPI(
    title="Loja Cafe Planalto",
    version="0.1.0",
    lifespan=lifespan,
)


class PedidoEntrada(BaseModel):
    produto_id: int = Field(gt=0)
    quantidade: int = Field(ge=1, le=100)


@contextmanager
def conexao_db():
    try:
        with pool.connection() as conn:
            yield conn

    except (psycopg.Error, PoolTimeout) as exc:
        logger.warning(
            "Falha de acesso ao banco: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=503,
            detail="Banco de dados indisponivel",
        ) from exc


@app.get("/produtos")
def listar_produtos():
    with conexao_db() as conn:
        produtos = conn.execute(
            """
            SELECT id, nome, descricao, preco
            FROM produtos
            ORDER BY id
            """
        ).fetchall()

    return produtos


@app.post("/pedidos", status_code=201)
def criar_pedido(pedido: PedidoEntrada):
    with conexao_db() as conn:
        resultado = conn.execute(
            """
            INSERT INTO pedidos (
                produto_id,
                quantidade,
                valor_total
            )
            SELECT id, %s, preco * %s
            FROM produtos
            WHERE id = %s
            RETURNING id, produto_id, quantidade,
                      valor_total, criado_em
            """,
            (
                pedido.quantidade,
                pedido.quantidade,
                pedido.produto_id,
            ),
        ).fetchone()

        if resultado is None:
            raise HTTPException(
                status_code=404,
                detail="Produto nao encontrado",
            )

    return resultado


@app.get("/health")
def health():
    with conexao_db() as conn:
        conn.execute("SELECT 1").fetchone()

    return {
        "status": "ok",
        "db": "ok",
    }
