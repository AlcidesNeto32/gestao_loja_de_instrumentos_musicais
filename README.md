# Análise de vendas e estoque — loja de instrumentos musicais

Projeto de portfólio para modelar uma loja fictícia de instrumentos, gerar uma base reproduzível, responder perguntas de negócio com SQL e Python e visualizar os resultados. Os dados são artificiais; não representam uma empresa ou clientes reais.

## Objetivo

Construir um fluxo analítico de ponta a ponta: esquema relacional no PostgreSQL, carga fictícia reproduzível, consultas de negócio, funções que retornam DataFrames Pandas, gráficos PNG e testes unitários para regras e cálculos.

## Perguntas de negócio

- Como evolui o faturamento mensal e qual é o ticket médio?
- Quais produtos e clientes concentram mais vendas?
- Quais categorias têm maior margem bruta?
- Quais produtos estão abaixo do estoque mínimo ou em ruptura?
- Como variam as vendas por mês e categoria, e qual é o giro de estoque?
- Há sazonalidade de vendas em novembro e dezembro?

As consultas estão comentadas e ordenadas por dificuldade em [`sql/queries.sql`](sql/queries.sql). Todas as métricas de venda consideram pedidos pagos. A margem usa o custo unitário atual cadastrado, pois o esquema não mantém histórico do custo no item vendido.

## Tecnologias

- PostgreSQL e SQL para o esquema relacional e análises, incluindo CTEs e funções de janela.
- Python e Faker para gerar dados fictícios com seed fixa.
- `psycopg2` para conectar ao banco; Pandas para tratar e analisar resultados em DataFrames.
- Seaborn e Matplotlib para gráficos; pytest para testes unitários.

## Modelo de dados

```mermaid
erDiagram
    CATEGORIAS ||--o{ PRODUTOS : classifica
    FORNECEDORES ||--o{ PRODUTOS : fornece
    CLIENTES ||--o{ PEDIDOS : realiza
    PEDIDOS ||--|{ ITENS_PEDIDO : contem
    PRODUTOS ||--o{ ITENS_PEDIDO : aparece_em
    PRODUTOS ||--o{ MOVIMENTACOES_ESTOQUE : movimenta
    ITENS_PEDIDO o|--o{ MOVIMENTACOES_ESTOQUE : gera_saida
```

O esquema detalhado e as decisões sobre saldo calculado pelo histórico de movimentações estão em [`docs/modelo_relacional.md`](docs/modelo_relacional.md). A saída de estoque é vinculada ao item do pedido que a originou.

## Estrutura do projeto

```text
.
├── docs/
│   ├── analises_python.md
│   ├── carga_de_dados.md
│   ├── graficos.md
│   ├── modelo_relacional.md
│   └── testes.md
├── outputs/                         # PNGs e conclusões gerados
├── scripts/
│   └── gerar_dados.py               # carga fictícia reprodutível
├── sql/
│   ├── queries.sql                  # consultas analíticas comentadas
│   └── schema.sql                   # definição do banco
├── src/musica_vendas_estoque/
│   ├── analytics.py                 # PostgreSQL → DataFrames
│   ├── metrics.py                   # validação e cálculos puros
│   └── plots.py                     # geração de gráficos PNG
├── tests/                           # testes pytest com dados pequenos
├── .env.example
├── requirements.txt
└── requirements-dev.txt
```

## Como executar

Os comandos a seguir consideram PostgreSQL local acessível em `localhost:5432` e usuário `postgres`. Ajuste host, porta, usuário e senha à sua instalação.

### 1. Criar ambiente e instalar dependências

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

`requirements-dev.txt` instala as dependências do projeto e acrescenta pytest.

### 2. Configurar o banco e o `.env`

```bash
cp .env.example .env
```

Edite `.env` com `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` e `PGPASSWORD`. O `.env` está no `.gitignore`; mantenha nele apenas credenciais locais e não o compartilhe.

Crie o banco e aplique o esquema:

```bash
createdb -h localhost -p 5432 -U postgres musica_vendas_estoque
psql -h localhost -p 5432 -U postgres -d musica_vendas_estoque -f sql/schema.sql
```

### 3. Gerar e carregar os dados

```bash
python scripts/gerar_dados.py
```

O script usa seed fixa `20261211` e carrega 60 produtos, 15 fornecedores, 300 clientes e 2.400 pedidos em um intervalo de 24 meses. Novembro e dezembro recebem peso sazonal maior. O estoque começa com compras de fornecedores e é reposto antes de saídas que poderiam deixá-lo negativo. A carga exige as tabelas vazias e é feita em uma transação.

### 4. Rodar as consultas e análises

Para executar as consultas SQL:

```bash
psql -h localhost -p 5432 -U postgres -d musica_vendas_estoque -f sql/queries.sql
```

Para consultar pelo pacote Python (da raiz do repositório):

```bash
PYTHONPATH=src python - <<'PY'
from musica_vendas_estoque import (
    faturamento_mensal,
    margem_por_categoria,
    produtos_mais_vendidos,
    clientes_recorrentes,
)

print(faturamento_mensal())
print(produtos_mais_vendidos(limite=10))
print(margem_por_categoria())
print(clientes_recorrentes(minimo_pedidos=2))
PY
```

As funções carregam credenciais do `.env` e devolvem DataFrames Pandas tratados. Para gerar ou atualizar as figuras consultando o banco:

```bash
PYTHONPATH=src python -m musica_vendas_estoque.plots
```

### 5. Executar os testes

```bash
pytest
```

Os testes usam fixtures pequenas e fixas, não precisam de PostgreSQL e cobrem validação de itens, margem, ticket médio, giro, divisão por zero e tratamento de tipos/datas/nulos. Consulte [`docs/testes.md`](docs/testes.md) para o que cada grupo garante.

## Gráficos

Os PNGs abaixo foram gerados com DataFrames derivados dos dados fictícios determinísticos da Etapa 2 (seed `20261211`). Na geração desta versão, o PostgreSQL não estava acessível; após carregar o banco, o comando acima recria os gráficos diretamente das consultas PostgreSQL. Novembro é destacado como o mês da Black Friday porque os dados são agregados mensalmente.

### Faturamento mensal

![Faturamento mensal com destaque para novembro e dezembro](outputs/faturamento_mensal.png)

O pico está em dezembro de 2024, e a média de novembro e dezembro supera a dos outros meses.

### Dez produtos mais vendidos

![Dez produtos mais vendidos por unidades](outputs/produtos_mais_vendidos.png)

Encordoamento Azul céu profundo 07 lidera com 119 unidades vendidas.

### Margem bruta por categoria

![Margem percentual por categoria](outputs/margem_por_categoria.png)

Sopro tem a maior margem (38,9%), enquanto Violões e cordas tem a menor (30,4%).

### Vendas mensais por categoria

![Mapa de calor do faturamento mensal por categoria](outputs/vendas_mes_categoria.png)

Áudio e amplificação tem a maior combinação mensal, com R$ 646.213 em dezembro de 2024.

### Estoque atual versus mínimo

![Estoque atual e mínimo operacional por produto](outputs/estoque_vs_minimo.png)

35 dos 60 produtos estão abaixo do mínimo de 10 unidades, incluindo 2 em ruptura.

As conclusões também estão registradas em [`outputs/conclusoes_graficos.md`](outputs/conclusoes_graficos.md).

## Lições aprendidas

- Registrar o preço praticado no item do pedido preserva o histórico de vendas; para calcular margem histórica com precisão, também é necessário persistir o custo vigente no momento da venda.
- Calcular o saldo por entradas e saídas deixa o histórico auditável e exige ordenar movimentações no tempo para validar que o estoque não fique negativo.
- Uma seed fixa facilita reproduzir a carga, comparar consultas e depurar resultados; a sazonalidade precisa ser codificada explicitamente nos pesos de geração.
- Agregar antes de calcular ticket médio evita que pedidos com mais itens contem como vários pedidos.
- Separar SQL, cálculos puros, tratamento dos DataFrames e visualização facilita reutilizar e testar cada parte.
- Métricas como giro dependem da definição usada: aqui o estoque médio é aproximado pela média dos saldos inicial e final do período.
