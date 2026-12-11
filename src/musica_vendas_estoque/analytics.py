"""Consultas reutilizáveis de vendas e estoque, retornadas como DataFrames."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterable

import pandas as pd


def conectar():
    """Abre conexão PostgreSQL com as variáveis PG* do arquivo .env."""
    import psycopg2
    from dotenv import load_dotenv

    raiz = Path(__file__).resolve().parents[2]
    load_dotenv(raiz / ".env")
    obrigatorias = ("PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD")
    faltantes = [chave for chave in obrigatorias if not os.getenv(chave)]
    if faltantes:
        raise ValueError("Variáveis ausentes no .env: " + ", ".join(faltantes))
    return psycopg2.connect(
        host=os.environ["PGHOST"],
        port=os.getenv("PGPORT", "5432"),
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"],
        connect_timeout=10,
    )


def tratar_dataframe(
    df: pd.DataFrame,
    *,
    datas: Iterable[str] = (),
    inteiros: Iterable[str] = (),
    numeros: Iterable[str] = (),
    textos: Iterable[str] = (),
) -> pd.DataFrame:
    """Normaliza nulos e converte colunas para tipos Pandas previsíveis."""
    resultado = df.copy()
    resultado.replace(r"^\s*$", pd.NA, regex=True, inplace=True)
    for coluna in datas:
        if coluna in resultado:
            resultado[coluna] = pd.to_datetime(
                resultado[coluna], errors="coerce"
            ).astype("datetime64[ns]")
    for coluna in inteiros:
        if coluna in resultado:
            resultado[coluna] = pd.to_numeric(resultado[coluna], errors="coerce").astype("Int64")
    for coluna in numeros:
        if coluna in resultado:
            resultado[coluna] = pd.to_numeric(resultado[coluna], errors="coerce")
    for coluna in textos:
        if coluna in resultado:
            resultado[coluna] = resultado[coluna].astype("string").fillna("Não informado")
    return resultado


def _consultar_dataframe(
    sql: str,
    params: Any = None,
    conexao=None,
    *,
    datas: Iterable[str] = (),
    inteiros: Iterable[str] = (),
    numeros: Iterable[str] = (),
    textos: Iterable[str] = (),
) -> pd.DataFrame:
    """Executa SQL, fecha conexão própria e devolve resultado limpo."""
    propria = conexao is None
    conn = conectar() if propria else conexao
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            colunas = [coluna[0] for coluna in cursor.description]
            df = pd.DataFrame.from_records(cursor.fetchall(), columns=colunas)
        return tratar_dataframe(
            df, datas=datas, inteiros=inteiros, numeros=numeros, textos=textos
        )
    finally:
        if propria:
            conn.close()


def faturamento_mensal(inicio=None, fim=None, conexao=None) -> pd.DataFrame:
    """Retorna mês e faturamento pago; fim é exclusivo e datas ausentes não limitam."""
    filtros = ["p.status = 'pago'"]
    params = {}
    if inicio is not None:
        filtros.append("p.criado_em >= %(inicio)s")
        params["inicio"] = inicio
    if fim is not None:
        filtros.append("p.criado_em < %(fim)s")
        params["fim"] = fim
    sql = f"""
        SELECT date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date AS mes,
               SUM(ip.quantidade * ip.preco_unitario) AS faturamento
        FROM pedidos AS p
        JOIN itens_pedido AS ip ON ip.pedido_id = p.id
        WHERE {' AND '.join(filtros)}
        GROUP BY date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date
        ORDER BY mes
    """
    return _consultar_dataframe(
        sql, params or None, conexao, datas=("mes",), numeros=("faturamento",)
    )


def produtos_mais_vendidos(limite: int = 10, conexao=None) -> pd.DataFrame:
    """Retorna SKU, nome, unidades e faturamento dos produtos pagos mais vendidos."""
    if not isinstance(limite, int) or isinstance(limite, bool) or limite < 1:
        raise ValueError("limite deve ser um inteiro positivo")
    sql = """
        SELECT pr.id AS produto_id, pr.sku, pr.nome,
               SUM(ip.quantidade) AS unidades_vendidas,
               SUM(ip.quantidade * ip.preco_unitario) AS faturamento
        FROM pedidos AS p
        JOIN itens_pedido AS ip ON ip.pedido_id = p.id
        JOIN produtos AS pr ON pr.id = ip.produto_id
        WHERE p.status = 'pago'
        GROUP BY pr.id, pr.sku, pr.nome
        ORDER BY unidades_vendidas DESC, pr.sku
        LIMIT %(limite)s
    """
    return _consultar_dataframe(
        sql,
        {"limite": limite},
        conexao,
        inteiros=("produto_id", "unidades_vendidas"),
        numeros=("faturamento",),
        textos=("sku", "nome"),
    )


def margem_por_categoria(conexao=None) -> pd.DataFrame:
    """Retorna receita, custo, lucro bruto e margem percentual por categoria."""
    sql = """
        SELECT c.id AS categoria_id, c.nome AS categoria,
               SUM(ip.quantidade * ip.preco_unitario) AS receita,
               SUM(ip.quantidade * pr.custo_unitario) AS custo,
               SUM(ip.quantidade * (ip.preco_unitario - pr.custo_unitario)) AS lucro_bruto,
               100.0 * SUM(ip.quantidade * (ip.preco_unitario - pr.custo_unitario))
                   / NULLIF(SUM(ip.quantidade * ip.preco_unitario), 0) AS margem_percentual
        FROM pedidos AS p
        JOIN itens_pedido AS ip ON ip.pedido_id = p.id
        JOIN produtos AS pr ON pr.id = ip.produto_id
        JOIN categorias AS c ON c.id = pr.categoria_id
        WHERE p.status = 'pago'
        GROUP BY c.id, c.nome
        ORDER BY margem_percentual DESC
    """
    return _consultar_dataframe(
        sql,
        conexao=conexao,
        inteiros=("categoria_id",),
        numeros=("receita", "custo", "lucro_bruto", "margem_percentual"),
        textos=("categoria",),
    )


def produtos_ruptura_ou_estoque_baixo(minimo: int = 10, conexao=None) -> pd.DataFrame:
    """Retorna saldo, mínimo e situação para produtos abaixo do limite (ruptura = zero)."""
    if not isinstance(minimo, int) or isinstance(minimo, bool) or minimo < 0:
        raise ValueError("minimo deve ser um inteiro não negativo")
    sql = """
        WITH saldos AS (
            SELECT pr.id AS produto_id,
                   COALESCE(SUM(CASE WHEN me.tipo = 'entrada' THEN me.quantidade
                                     WHEN me.tipo = 'saida' THEN -me.quantidade END), 0) AS saldo
            FROM produtos AS pr
            LEFT JOIN movimentacoes_estoque AS me ON me.produto_id = pr.id
            GROUP BY pr.id
        )
        SELECT pr.id AS produto_id, pr.sku, pr.nome, s.saldo,
               %(minimo)s::integer AS estoque_minimo,
               CASE WHEN s.saldo <= 0 THEN 'ruptura' ELSE 'estoque baixo' END AS situacao
        FROM saldos AS s
        JOIN produtos AS pr ON pr.id = s.produto_id
        WHERE s.saldo < %(minimo)s
        ORDER BY s.saldo, pr.sku
    """
    return _consultar_dataframe(
        sql,
        {"minimo": minimo},
        conexao,
        inteiros=("produto_id", "saldo", "estoque_minimo"),
        textos=("sku", "nome", "situacao"),
    )


def estoque_atual(minimo: int = 10, conexao=None) -> pd.DataFrame:
    """Retorna todos os produtos com saldo atual, mínimo e situação de estoque."""
    if not isinstance(minimo, int) or isinstance(minimo, bool) or minimo < 0:
        raise ValueError("minimo deve ser um inteiro não negativo")
    sql = """
        WITH saldos AS (
            SELECT pr.id AS produto_id,
                   COALESCE(SUM(CASE WHEN me.tipo = 'entrada' THEN me.quantidade
                                     WHEN me.tipo = 'saida' THEN -me.quantidade END), 0) AS saldo
            FROM produtos AS pr
            LEFT JOIN movimentacoes_estoque AS me ON me.produto_id = pr.id
            GROUP BY pr.id
        )
        SELECT pr.id AS produto_id, pr.sku, pr.nome, s.saldo AS estoque_atual,
               %(minimo)s::integer AS estoque_minimo,
               CASE WHEN s.saldo <= 0 THEN 'ruptura'
                    WHEN s.saldo < %(minimo)s THEN 'estoque baixo'
                    ELSE 'normal' END AS situacao
        FROM saldos AS s
        JOIN produtos AS pr ON pr.id = s.produto_id
        ORDER BY s.saldo, pr.sku
    """
    return _consultar_dataframe(
        sql,
        {"minimo": minimo},
        conexao,
        inteiros=("produto_id", "estoque_atual", "estoque_minimo"),
        textos=("sku", "nome", "situacao"),
    )


def vendas_mensais_por_categoria(inicio=None, fim=None, conexao=None) -> pd.DataFrame:
    """Retorna mês, categoria e faturamento pago para montar séries ou heatmaps."""
    filtros = ["p.status = 'pago'"]
    params = {}
    if inicio is not None:
        filtros.append("p.criado_em >= %(inicio)s")
        params["inicio"] = inicio
    if fim is not None:
        filtros.append("p.criado_em < %(fim)s")
        params["fim"] = fim
    sql = f"""
        SELECT date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date AS mes,
               c.nome AS categoria,
               SUM(ip.quantidade * ip.preco_unitario) AS faturamento
        FROM pedidos AS p
        JOIN itens_pedido AS ip ON ip.pedido_id = p.id
        JOIN produtos AS pr ON pr.id = ip.produto_id
        JOIN categorias AS c ON c.id = pr.categoria_id
        WHERE {' AND '.join(filtros)}
        GROUP BY date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date, c.id, c.nome
        ORDER BY mes, categoria
    """
    return _consultar_dataframe(
        sql, params or None, conexao,
        datas=("mes",), numeros=("faturamento",), textos=("categoria",),
    )


def clientes_recorrentes(minimo_pedidos: int = 2, conexao=None) -> pd.DataFrame:
    """Retorna clientes com ao menos N pedidos pagos, contagem e valor total comprado."""
    if not isinstance(minimo_pedidos, int) or isinstance(minimo_pedidos, bool) or minimo_pedidos < 1:
        raise ValueError("minimo_pedidos deve ser um inteiro positivo")
    sql = """
        SELECT cl.id AS cliente_id, cl.nome, cl.cidade, cl.estado,
               COUNT(DISTINCT p.id) AS pedidos_pagos,
               SUM(ip.quantidade * ip.preco_unitario) AS total_comprado
        FROM clientes AS cl
        JOIN pedidos AS p ON p.cliente_id = cl.id
        JOIN itens_pedido AS ip ON ip.pedido_id = p.id
        WHERE p.status = 'pago'
        GROUP BY cl.id, cl.nome, cl.cidade, cl.estado
        HAVING COUNT(DISTINCT p.id) >= %(minimo_pedidos)s
        ORDER BY pedidos_pagos DESC, total_comprado DESC
    """
    return _consultar_dataframe(
        sql,
        {"minimo_pedidos": minimo_pedidos},
        conexao,
        inteiros=("cliente_id", "pedidos_pagos"),
        numeros=("total_comprado",),
        textos=("nome", "cidade", "estado"),
    )
