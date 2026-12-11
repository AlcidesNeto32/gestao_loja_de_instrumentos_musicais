import pandas as pd
import pytest

from musica_vendas_estoque.metrics import (
    calcular_giro,
    calcular_margem,
    calcular_ticket_medio,
    validar_itens_venda,
)


def test_validar_itens_venda_aceita_quantidades_e_precos_validos(itens_validos):
    """Linhas válidas e produto único por pedido passam sem alterar dados."""
    assert validar_itens_venda(itens_validos) is None


def test_validar_itens_venda_rejeita_colunas_obrigatorias_ausentes():
    """Indica falha de estrutura antes de tentar calcular uma venda."""
    with pytest.raises(ValueError, match="Colunas obrigatórias ausentes"):
        validar_itens_venda(pd.DataFrame({"pedido_id": [1]}))


@pytest.mark.parametrize(
    ("coluna", "valor", "mensagem"),
    [
        ("quantidade", 0, "inteiro positivo"),
        ("quantidade", 1.5, "inteiro positivo"),
        ("preco_unitario", -2, "positivo"),
        ("preco_unitario", "inválido", "numérico"),
    ],
)
def test_validar_itens_venda_rejeita_dados_invalidos(itens_validos, coluna, valor, mensagem):
    """Rejeita quantidade fracionária/não positiva e preços inválidos."""
    itens_validos = itens_validos.astype(object)
    itens_validos.loc[0, coluna] = valor
    with pytest.raises(ValueError, match=mensagem):
        validar_itens_venda(itens_validos)


def test_validar_itens_venda_rejeita_produto_repetido_no_pedido(itens_validos):
    """Replica a regra de unicidade (pedido_id, produto_id) do banco."""
    itens_validos.loc[1, ["pedido_id", "produto_id"]] = [1, 10]
    with pytest.raises(ValueError, match="mais de uma vez"):
        validar_itens_venda(itens_validos)


def test_validar_itens_venda_rejeita_valores_nulos(itens_validos):
    """Campos necessários para a venda não podem faltar."""
    itens_validos["quantidade"] = itens_validos["quantidade"].astype("Int64")
    itens_validos.loc[0, "quantidade"] = pd.NA
    with pytest.raises(ValueError, match="não podem conter nulos"):
        validar_itens_venda(itens_validos)


def test_calcular_margem_retorna_lucro_bruto_e_percentual():
    """Calcula margem sobre receita e permite margem negativa quando custo excede venda."""
    entrada = pd.DataFrame(
        [
            {"categoria": "Cordas", "receita": 100.0, "custo": 60.0},
            {"categoria": "Sopro", "receita": 50.0, "custo": 75.0},
        ]
    )
    resultado = calcular_margem(entrada).set_index("categoria")
    assert resultado.loc["Cordas", "lucro_bruto"] == pytest.approx(40.0)
    assert resultado.loc["Cordas", "margem_percentual"] == pytest.approx(40.0)
    assert resultado.loc["Sopro", "margem_percentual"] == pytest.approx(-50.0)


def test_calcular_margem_trata_receita_zero_sem_divisao_por_zero():
    """Quando não há receita, mantém lucro calculável e margem nula, não infinita."""
    entrada = pd.DataFrame([{"categoria": "Sem venda", "receita": 0.0, "custo": 0.0}])
    resultado = calcular_margem(entrada)
    assert resultado.loc[0, "lucro_bruto"] == 0
    assert pd.isna(resultado.loc[0, "margem_percentual"])


def test_calcular_ticket_medio_agrupa_pedidos_por_mes(pedidos_por_mes):
    """Média mensal usa um total por pedido e conta pedidos, sem contar itens."""
    resultado = calcular_ticket_medio(pedidos_por_mes).set_index("mes")
    janeiro = pd.Timestamp("2025-01-01")
    fevereiro = pd.Timestamp("2025-02-01")
    assert resultado.loc[janeiro, "ticket_medio"] == pytest.approx(80.0)
    assert resultado.loc[janeiro, "pedidos"] == 2
    assert resultado.loc[fevereiro, "ticket_medio"] == pytest.approx(20.0)
    assert resultado.loc[fevereiro, "pedidos"] == 1


def test_calcular_giro_cobre_sem_vendas_e_estoque_zero():
    """Produto sem vendas tem giro zero; estoque médio zero deixa giro indefinido."""
    entrada = pd.DataFrame(
        [
            {"categoria": "Teclados", "unidades_vendidas": 20, "estoque_medio": 5},
            {"categoria": "Sopro", "unidades_vendidas": 0, "estoque_medio": 4},
            {"categoria": "Sem estoque", "unidades_vendidas": 3, "estoque_medio": 0},
        ]
    )
    resultado = calcular_giro(entrada).set_index("categoria")
    assert resultado.loc["Teclados", "giro"] == pytest.approx(4.0)
    assert resultado.loc["Sopro", "giro"] == pytest.approx(0.0)
    assert pd.isna(resultado.loc["Sem estoque", "giro"])


def test_calcular_ticket_medio_com_entrada_vazia_devolve_dataframe_vazio():
    """Uma janela sem pedidos retorna o esquema de saída sem erro."""
    vazio = pd.DataFrame(columns=["pedido_id", "mes", "total_pedido"])
    resultado = calcular_ticket_medio(vazio)
    assert resultado.empty
    assert list(resultado.columns) == ["mes", "ticket_medio", "pedidos"]
