"""Ferramentas de análise da loja de instrumentos musicais."""

from .analytics import (
    clientes_recorrentes,
    estoque_atual,
    faturamento_mensal,
    margem_por_categoria,
    produtos_mais_vendidos,
    produtos_ruptura_ou_estoque_baixo,
    tratar_dataframe,
    vendas_mensais_por_categoria,
)
from .metrics import calcular_giro, calcular_margem, calcular_ticket_medio, validar_itens_venda


__all__ = [
    "clientes_recorrentes",
    "calcular_giro",
    "calcular_margem",
    "calcular_ticket_medio",
    "estoque_atual",
    "faturamento_mensal",
    "margem_por_categoria",
    "produtos_mais_vendidos",
    "produtos_ruptura_ou_estoque_baixo",
    "tratar_dataframe",
    "validar_itens_venda",
    "vendas_mensais_por_categoria",
]
