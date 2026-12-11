# Etapa 4 — Análises em DataFrames

O pacote `src/musica_vendas_estoque` oferece funções Python que executam SQL no PostgreSQL e devolvem `pandas.DataFrame`. Cada função abre e fecha sua própria conexão por padrão; opcionalmente, aceite uma conexão existente com o argumento `conexao`, que permanece sob responsabilidade de quem a forneceu.

| Função | O que retorna |
| --- | --- |
| `faturamento_mensal(inicio=None, fim=None)` | Colunas `mes` (data) e `faturamento` (numérico), considerando pedidos pagos. `fim` é exclusivo. |
| `produtos_mais_vendidos(limite=10)` | `produto_id`, `sku`, `nome`, `unidades_vendidas` e `faturamento`, ordenados pelas unidades vendidas. |
| `margem_por_categoria()` | `categoria_id`, `categoria`, `receita`, `custo`, `lucro_bruto` e `margem_percentual`. O custo é o valor atual cadastrado no produto. |
| `produtos_ruptura_ou_estoque_baixo(minimo=10)` | Produtos abaixo do mínimo, com `saldo`, `estoque_minimo` e `situacao` (`ruptura` para saldo zero ou menor, `estoque baixo` para saldo positivo abaixo do mínimo). |
| `clientes_recorrentes(minimo_pedidos=2)` | Clientes com ao menos N pedidos pagos, incluindo `pedidos_pagos` e `total_comprado`. |

Os identificadores e quantidades inteiros usam o tipo anulável Pandas `Int64`; valores financeiros são convertidos para numérico; datas são convertidas para `datetime64`; textos são `string` e campos de texto nulos ficam como `Não informado`. Valores numéricos nulos permanecem nulos para não mascarar resultados.

Instale as dependências (Pandas já está listado em `requirements.txt`), configure o `.env` conforme `.env.example` e execute da raiz:

```bash
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python - <<'PY'
from musica_vendas_estoque import (
    clientes_recorrentes,
    faturamento_mensal,
    margem_por_categoria,
    produtos_mais_vendidos,
    produtos_ruptura_ou_estoque_baixo,
)

print(faturamento_mensal())
print(produtos_mais_vendidos(limite=10))
print(margem_por_categoria())
print(produtos_ruptura_ou_estoque_baixo(minimo=10))
print(clientes_recorrentes(minimo_pedidos=2))
PY
```

Para reutilizar uma conexão entre várias consultas, passe o mesmo objeto `psycopg2` como `conexao` às funções e feche-o no código chamador.
