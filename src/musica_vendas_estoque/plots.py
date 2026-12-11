"""Gera figuras PNG das análises de vendas e estoque."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter

from .analytics import (
    conectar,
    estoque_atual,
    faturamento_mensal,
    margem_por_categoria,
    produtos_mais_vendidos,
    vendas_mensais_por_categoria,
)


PALETA = {
    "principal": "#176B5B",
    "secundaria": "#267A9B",
    "destaque": "#E6A23C",
    "alerta": "#C94C4C",
    "neutro": "#65747B",
}
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def _reais(valor: float, casas: int = 0) -> str:
    """Formata número como moeda brasileira, com separadores pt-BR."""
    texto = f"{valor:,.{casas}f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _formatador_reais(valor, _posicao):
    return _reais(valor)


def _salvar(figura, caminho: Path) -> None:
    """Ajusta espaçamento e salva a figura em PNG."""
    figura.tight_layout()
    figura.savefig(caminho, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(figura)


def _grafico_faturamento(df: pd.DataFrame, caminho: Path) -> str:
    """Desenha faturamento mensal e destaca novembro e dezembro."""
    mensal = df.copy()
    mensal["mes"] = pd.to_datetime(mensal["mes"])
    grade = pd.date_range("2024-01-01", "2025-12-01", freq="MS")
    mensal = mensal.set_index("mes").reindex(grade, fill_value=0).rename_axis("mes").reset_index()
    fig, ax = plt.subplots(figsize=(13, 6))
    sns.lineplot(data=mensal, x="mes", y="faturamento", marker="o", linewidth=2.4,
                 color=PALETA["principal"], ax=ax, label="Faturamento")
    novembro = mensal[mensal["mes"].dt.month == 11]
    dezembro = mensal[mensal["mes"].dt.month == 12]
    ax.scatter(novembro["mes"], novembro["faturamento"], color=PALETA["destaque"],
               marker="D", s=75, zorder=4, label="Novembro · Black Friday")
    ax.scatter(dezembro["mes"], dezembro["faturamento"], color=PALETA["alerta"],
               marker="*", s=150, zorder=4, label="Dezembro · Natal")
    ax.set(title="Faturamento mensal", xlabel="Mês", ylabel="Faturamento (R$)")
    ax.yaxis.set_major_formatter(FuncFormatter(_formatador_reais))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b/%y"))
    ax.legend(frameon=False, ncols=3, loc="upper left")
    ax.grid(axis="y", alpha=0.25)
    _salvar(fig, caminho)

    maior = mensal.loc[mensal["faturamento"].idxmax()]
    media_especial = mensal[mensal["mes"].dt.month.isin([11, 12])]["faturamento"].mean()
    media_demais = mensal[~mensal["mes"].dt.month.isin([11, 12])]["faturamento"].mean()
    sazonal = "supera" if media_especial > media_demais else "não supera"
    return (f"O pico de faturamento ocorreu em {MESES[maior['mes'].month - 1]}/{maior['mes'].year}, "
            f"e a média de novembro e dezembro {sazonal} a dos demais meses.")


def _grafico_produtos(df: pd.DataFrame, caminho: Path) -> str:
    """Desenha os produtos líderes por unidades vendidas."""
    dados = df.sort_values("unidades_vendidas", ascending=True).copy()
    fig, ax = plt.subplots(figsize=(12, 7))
    sns.barplot(data=dados, x="unidades_vendidas", y="nome", color=PALETA["secundaria"], ax=ax)
    ax.set(title="10 produtos mais vendidos", xlabel="Unidades vendidas", ylabel="Produto")
    ax.bar_label(ax.containers[0], padding=4, fmt="%.0f")
    ax.grid(axis="x", alpha=0.25)
    ax.grid(axis="y", visible=False)
    _salvar(fig, caminho)
    if dados.empty:
        return "Não há vendas pagas para comparar produtos."
    lider = dados.iloc[-1]
    return f"{lider['nome']} lidera o ranking, com {int(lider['unidades_vendidas'])} unidades vendidas."


def _grafico_margens(df: pd.DataFrame, caminho: Path) -> str:
    """Desenha margem percentual agregada por categoria."""
    dados = df.sort_values("margem_percentual", ascending=True).copy()
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.barplot(data=dados, x="margem_percentual", y="categoria", color=PALETA["principal"], ax=ax)
    ax.set(title="Margem bruta por categoria", xlabel="Margem sobre receita (%)", ylabel="Categoria")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda valor, _pos: f"{valor:.0f}%"))
    ax.bar_label(ax.containers[0], padding=4, fmt="%.1f%%")
    ax.grid(axis="x", alpha=0.25)
    ax.grid(axis="y", visible=False)
    _salvar(fig, caminho)
    if dados.empty:
        return "Não há vendas pagas para calcular margens por categoria."
    maior, menor = dados.iloc[-1], dados.iloc[0]
    return (f"{maior['categoria']} tem a maior margem ({maior['margem_percentual']:.1f}%), "
            f"enquanto {menor['categoria']} tem a menor ({menor['margem_percentual']:.1f}%).")


def _grafico_calor(df: pd.DataFrame, caminho: Path) -> str:
    """Desenha heatmap do faturamento mensal por categoria."""
    dados = df.copy()
    if dados.empty:
        raise ValueError("Não há vendas por mês e categoria para gerar o mapa de calor.")
    dados["mes"] = pd.to_datetime(dados["mes"])
    dados["rotulo_mes"] = dados["mes"].map(lambda data: f"{MESES[data.month - 1]}/{data.year % 100:02d}")
    matriz = dados.pivot_table(index="categoria", columns="mes", values="faturamento", aggfunc="sum", fill_value=0)
    grade = pd.date_range("2024-01-01", "2025-12-01", freq="MS")
    matriz = matriz.reindex(columns=grade, fill_value=0)
    rotulos = [f"{MESES[data.month - 1]}/{data.year % 100:02d}" for data in grade]
    matriz.columns = rotulos
    anotacoes = matriz.apply(
        lambda coluna: coluna.map(lambda valor: f"{valor:,.0f}".replace(",", "."))
    )
    fig, ax = plt.subplots(figsize=(22, max(6, 1.2 * len(matriz))))
    mapa = sns.light_palette(PALETA["principal"], as_cmap=True)
    sns.heatmap(matriz, annot=anotacoes, fmt="", annot_kws={"fontsize": 7},
                cmap=mapa, linewidths=0.35,
                linecolor="white", cbar_kws={"label": "Faturamento (R$)", "format": FuncFormatter(_formatador_reais)},
                ax=ax)
    ax.set(title="Faturamento por mês e categoria", xlabel="Mês", ylabel="Categoria")
    ax.tick_params(axis="x", rotation=45)
    _salvar(fig, caminho)
    maior = dados.loc[dados["faturamento"].idxmax()]
    return (f"A maior combinação de vendas foi {maior['categoria']} em "
            f"{MESES[maior['mes'].month - 1]}/{maior['mes'].year}, com {_reais(maior['faturamento'])}.")


def _grafico_estoque(df: pd.DataFrame, caminho: Path) -> str:
    """Compara saldo atual e mínimo operacional para todos os produtos."""
    dados = df.sort_values("estoque_atual", ascending=True).copy()
    if dados.empty:
        raise ValueError("Não há produtos para comparar o estoque atual com o mínimo.")
    longo = dados.melt(
        id_vars=["nome", "situacao"],
        value_vars=["estoque_atual", "estoque_minimo"],
        var_name="tipo",
        value_name="unidades",
    )
    nomes = {"estoque_atual": "Estoque atual", "estoque_minimo": "Mínimo operacional"}
    longo["tipo"] = longo["tipo"].map(nomes)
    fig, ax = plt.subplots(figsize=(13, max(8, 0.28 * len(dados))))
    sns.barplot(data=longo, x="unidades", y="nome", hue="tipo",
                hue_order=["Estoque atual", "Mínimo operacional"],
                palette=[PALETA["secundaria"], PALETA["destaque"]], ax=ax)
    ax.set(title="Estoque atual versus mínimo", xlabel="Unidades em estoque", ylabel="Produto")
    ax.legend(title=None, frameon=False, loc="upper right", ncols=2)
    ax.grid(axis="x", alpha=0.25)
    ax.grid(axis="y", visible=False)
    _salvar(fig, caminho)
    abaixo = dados[dados["estoque_atual"] < dados["estoque_minimo"]]
    rupturas = int((dados["estoque_atual"] <= 0).sum())
    return (f"{len(abaixo)} de {len(dados)} produtos estão abaixo do mínimo de reposição, "
            f"incluindo {rupturas} em ruptura.")


def plotar_dataframes(dataframes: dict[str, pd.DataFrame], diretorio=None,
                      fonte: str = "DataFrames fornecidos pelo chamador") -> dict[str, object]:
    """Gera cinco PNGs e conclusões a partir do mapeamento de DataFrames recebido."""
    raiz = Path(__file__).resolve().parents[2]
    destino = Path(diretorio) if diretorio is not None else raiz / "outputs"
    destino.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook", palette=[PALETA["principal"], PALETA["secundaria"]])
    caminhos = {
        "faturamento_mensal": destino / "faturamento_mensal.png",
        "produtos_mais_vendidos": destino / "produtos_mais_vendidos.png",
        "margem_por_categoria": destino / "margem_por_categoria.png",
        "vendas_mes_categoria": destino / "vendas_mes_categoria.png",
        "estoque_vs_minimo": destino / "estoque_vs_minimo.png",
    }
    esperados = {"faturamento_mensal", "produtos_mais_vendidos", "margem_por_categoria",
                 "vendas_mensais_por_categoria", "estoque_atual"}
    faltantes = esperados.difference(dataframes)
    if faltantes:
        raise ValueError("DataFrames ausentes: " + ", ".join(sorted(faltantes)))
    conclusoes = {
        "Faturamento mensal": _grafico_faturamento(dataframes["faturamento_mensal"], caminhos["faturamento_mensal"]),
        "Produtos mais vendidos": _grafico_produtos(dataframes["produtos_mais_vendidos"], caminhos["produtos_mais_vendidos"]),
        "Margem por categoria": _grafico_margens(dataframes["margem_por_categoria"], caminhos["margem_por_categoria"]),
        "Vendas por mês e categoria": _grafico_calor(dataframes["vendas_mensais_por_categoria"], caminhos["vendas_mes_categoria"]),
        "Estoque atual versus mínimo": _grafico_estoque(dataframes["estoque_atual"], caminhos["estoque_vs_minimo"]),
    }
    relatorio = destino / "conclusoes_graficos.md"
    conteudo = f"# Conclusões dos gráficos\n\nFonte: {fonte}.\n\n"
    for titulo, conclusao in conclusoes.items():
        conteudo += f"- **{titulo}:** {conclusao}\n"
    relatorio.write_text(conteudo, encoding="utf-8")
    return {"graficos": caminhos, "conclusoes": conclusoes, "relatorio": relatorio}


def gerar_graficos(diretorio=None, conexao=None) -> dict[str, object]:
    """Consulta o PostgreSQL, gera cinco PNGs e devolve conclusões calculadas."""
    propria = conexao is None
    conn = conectar() if propria else conexao
    try:
        dados = {
            "faturamento_mensal": faturamento_mensal("2024-01-01", "2026-01-01", conexao=conn),
            "produtos_mais_vendidos": produtos_mais_vendidos(10, conexao=conn),
            "margem_por_categoria": margem_por_categoria(conexao=conn),
            "vendas_mensais_por_categoria": vendas_mensais_por_categoria(
                "2024-01-01", "2026-01-01", conexao=conn
            ),
            "estoque_atual": estoque_atual(10, conexao=conn),
        }
        return plotar_dataframes(dados, diretorio, fonte="resultados das consultas PostgreSQL do projeto")
    finally:
        if propria:
            conn.close()


if __name__ == "__main__":
    resultado = gerar_graficos()
    for nome, caminho in resultado["graficos"].items():
        print(f"{nome}: {caminho}")
    print(f"Conclusões: {resultado['relatorio']}")
