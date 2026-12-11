"""Ferramentas de análise da loja de instrumentos musicais."""

from analytics import (
    clientes_recorrentes,
    faturamento_mensal,
    margem_por_categoria,
    produtos_mais_vendidos,
    produtos_ruptura_ou_estoque_baixo,
)


__all__ = [
    "clientes_recorrentes",
    "faturamento_mensal",
    "margem_por_categoria",
    "produtos_mais_vendidos",
    "produtos_ruptura_ou_estoque_baixo",
]
