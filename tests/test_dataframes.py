import pandas as pd

from musica_vendas_estoque.analytics import tratar_dataframe


def test_tratar_dataframe_converte_tipos_datas_e_normaliza_nulos():
    """Datas inválidas viram NaT, inteiros preservam nulos e textos vazios ganham rótulo."""
    entrada = pd.DataFrame(
        {
            "mes": ["2025-01-01", "data incorreta"],
            "unidades": ["3", None],
            "faturamento": ["12.5", "inválido"],
            "categoria": ["Cordas", "   "],
        }
    )
    resultado = tratar_dataframe(
        entrada,
        datas=("mes",),
        inteiros=("unidades",),
        numeros=("faturamento",),
        textos=("categoria",),
    )
    assert pd.api.types.is_datetime64_ns_dtype(resultado["mes"])
    assert resultado.loc[0, "mes"] == pd.Timestamp("2025-01-01")
    assert pd.isna(resultado.loc[1, "mes"])
    assert str(resultado["unidades"].dtype) == "Int64"
    assert resultado.loc[0, "unidades"] == 3
    assert pd.isna(resultado.loc[1, "unidades"])
    assert resultado.loc[0, "faturamento"] == 12.5
    assert pd.isna(resultado.loc[1, "faturamento"])
    assert resultado.loc[1, "categoria"] == "Não informado"
    assert entrada.loc[1, "categoria"].isspace()  # entrada original não sofre mutação
