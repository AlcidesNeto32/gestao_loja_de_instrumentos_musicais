# Etapa 5 — Gráficos

O módulo `src/musica_vendas_estoque/plots.py` cria cinco figuras PNG com Seaborn e Matplotlib, usando os DataFrames da Etapa 4 e as consultas de apoio para vendas por mês/categoria e saldo atual. A paleta é compartilhada, as séries monetárias usam reais e o estoque compara todos os produtos com o mínimo operacional de 10 unidades.

As cinco figuras presentes em `outputs/` foram geradas com DataFrames construídos a partir do gerador fictício da Etapa 2 (seed `20261211`), pois o PostgreSQL não estava acessível durante a geração. O relatório indica essa origem; após carregar o banco, o comando abaixo gera as figuras diretamente dos resultados PostgreSQL.

Os gráficos são salvos em `outputs/`:

- `faturamento_mensal.png`: linha mensal, destacando novembro (Black Friday) e dezembro (Natal).
- `produtos_mais_vendidos.png`: dez produtos com mais unidades vendidas.
- `margem_por_categoria.png`: margem bruta percentual por categoria.
- `vendas_mes_categoria.png`: mapa de calor do faturamento mensal por categoria.
- `estoque_vs_minimo.png`: estoque atual e mínimo operacional para cada produto.
- `conclusoes_graficos.md`: uma conclusão de negócio calculada para cada figura.

Na raiz do projeto, instale as dependências e execute:

```bash
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python -m musica_vendas_estoque.plots
```

O comando usa as credenciais PostgreSQL configuradas em `.env`. Novembro é usado como destaque mensal para Black Friday, pois a granularidade da consulta é mensal; não representa isoladamente o dia da promoção.

Também é possível reutilizar `plotar_dataframes(dataframes, diretorio=...)`, passando um dicionário com as chaves `faturamento_mensal`, `produtos_mais_vendidos`, `margem_por_categoria`, `vendas_mensais_por_categoria` e `estoque_atual`. Ela salva os PNGs e devolve os caminhos e conclusões calculadas.
