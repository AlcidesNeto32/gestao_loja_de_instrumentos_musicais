"""Validações e cálculos puros usados nas análises da loja."""

from __future__ import annotations

import pandas as pd


def validar_itens_venda(itens: pd.DataFrame) -> None:
    """Valida colunas, valores positivos e unicidade de produto por pedido."""
    obrigatorias = {"pedido_id", "produto_id", "quantidade", "preco_unitario"}
    faltantes = obrigatorias.difference(itens.columns)
    if faltantes:
        raise ValueError("Colunas obrigatórias ausentes: " + ", ".join(sorted(faltantes)))
    if itens[list(obrigatorias)].isna().any().any():
        raise ValueError("Itens de venda não podem conter nulos nas colunas obrigatórias")
    quantidades = pd.to_numeric(itens["quantidade"], errors="coerce")
    precos = pd.to_numeric(itens["preco_unitario"], errors="coerce")
    if quantidades.isna().any() or (quantidades <= 0).any() or (quantidades % 1 != 0).any():
        raise ValueError("quantidade deve ser um inteiro positivo")
    if precos.isna().any() or (precos <= 0).any():
        raise ValueError("preco_unitario deve ser positivo e numérico")
    if itens.duplicated(["pedido_id", "produto_id"]).any():
        raise ValueError("O mesmo produto não pode aparecer mais de uma vez no pedido")


def calcular_margem(categorias: pd.DataFrame) -> pd.DataFrame:
    """Calcula lucro bruto e margem percentual de cada linha categoria/receita/custo."""
    obrigatorias = {"categoria", "receita", "custo"}
    faltantes = obrigatorias.difference(categorias.columns)
    if faltantes:
        raise ValueError("Colunas obrigatórias ausentes: " + ", ".join(sorted(faltantes)))
    resultado = categorias.copy()
    for coluna in ("receita", "custo"):
        resultado[coluna] = pd.to_numeric(resultado[coluna], errors="coerce")
    if resultado[["receita", "custo"]].isna().any().any():
        raise ValueError("receita e custo devem ser numéricos e não nulos")
    if (resultado[["receita", "custo"]] < 0).any().any():
        raise ValueError("receita e custo não podem ser negativos")
    resultado["lucro_bruto"] = resultado["receita"] - resultado["custo"]
    resultado["margem_percentual"] = (
        100 * resultado["lucro_bruto"] / resultado["receita"].where(resultado["receita"] != 0)
    ).astype("Float64")
    return resultado


def calcular_ticket_medio(pedidos: pd.DataFrame) -> pd.DataFrame:
    """Agrega total por pedido e retorna ticket médio e quantidade por mês."""
    obrigatorias = {"pedido_id", "mes", "total_pedido"}
    faltantes = obrigatorias.difference(pedidos.columns)
    if faltantes:
        raise ValueError("Colunas obrigatórias ausentes: " + ", ".join(sorted(faltantes)))
    dados = pedidos.copy()
    dados["mes"] = pd.to_datetime(dados["mes"], errors="coerce").dt.to_period("M").dt.to_timestamp()
    dados["total_pedido"] = pd.to_numeric(dados["total_pedido"], errors="coerce")
    if dados[["pedido_id", "mes", "total_pedido"]].isna().any().any():
        raise ValueError("pedido_id, mes e total_pedido são obrigatórios e devem ser válidos")
    if (dados["total_pedido"] <= 0).any():
        raise ValueError("total_pedido deve ser positivo")
    if dados["pedido_id"].duplicated().any():
        raise ValueError("Cada pedido deve ter somente um total")
    return (
        dados.groupby("mes", as_index=False)
        .agg(ticket_medio=("total_pedido", "mean"), pedidos=("pedido_id", "count"))
        .sort_values("mes", ignore_index=True)
    )


def calcular_giro(categorias: pd.DataFrame) -> pd.DataFrame:
    """Calcula unidades vendidas sobre estoque médio; giro indefinido fica nulo."""
    obrigatorias = {"categoria", "unidades_vendidas", "estoque_medio"}
    faltantes = obrigatorias.difference(categorias.columns)
    if faltantes:
        raise ValueError("Colunas obrigatórias ausentes: " + ", ".join(sorted(faltantes)))
    resultado = categorias.copy()
    for coluna in ("unidades_vendidas", "estoque_medio"):
        resultado[coluna] = pd.to_numeric(resultado[coluna], errors="coerce")
    if resultado[["unidades_vendidas", "estoque_medio"]].isna().any().any():
        raise ValueError("unidades_vendidas e estoque_medio devem ser numéricos e não nulos")
    if (resultado[["unidades_vendidas", "estoque_medio"]] < 0).any().any():
        raise ValueError("unidades vendidas e estoque médio não podem ser negativos")
    resultado["giro"] = (
        resultado["unidades_vendidas"] / resultado["estoque_medio"].where(resultado["estoque_medio"] != 0)
    ).astype("Float64")
    return resultado
