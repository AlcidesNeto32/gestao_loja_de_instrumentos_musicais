import pandas as pd
import pytest


@pytest.fixture
def itens_validos():
    """Dois itens simples de pedidos diferentes para validar vendas."""
    return pd.DataFrame(
        [
            {"pedido_id": 1, "produto_id": 10, "quantidade": 2, "preco_unitario": 50.0},
            {"pedido_id": 2, "produto_id": 11, "quantidade": 1, "preco_unitario": 30.0},
        ]
    )


@pytest.fixture
def pedidos_por_mes():
    """Dois pedidos em janeiro e um em fevereiro, com totais conhecidos."""
    return pd.DataFrame(
        [
            {"pedido_id": 1, "mes": "2025-01-14", "total_pedido": 100.0},
            {"pedido_id": 2, "mes": "2025-01-28", "total_pedido": 60.0},
            {"pedido_id": 3, "mes": "2025-02-03", "total_pedido": 20.0},
        ]
    )
