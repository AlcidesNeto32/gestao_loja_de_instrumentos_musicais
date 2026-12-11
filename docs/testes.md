# Etapa 6 — Testes unitários

Os testes em `tests/` usam DataFrames pequenos e fixos; não precisam de PostgreSQL.
Instale dependências de desenvolvimento e execute na raiz do projeto:

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

O que cada grupo garante:

- `test_validar_itens_venda_*`: aceita venda válida e rejeita quantidade inválida, preço inválido, nulos/duplicidade conforme as regras de integridade do pedido.
- `test_calcular_margem_*`: confere lucro bruto, margem positiva/negativa e trata receita zero sem divisão por zero.
- `test_calcular_ticket_medio_*`: confere média e contagem por mês e garante retorno vazio quando não há pedidos.
- `test_calcular_giro_*`: confere giro normal, categoria sem vendas (giro zero) e estoque médio zero (giro indefinido/nulo).
- `test_tratar_dataframe_*`: verifica conversão de datas, inteiros anuláveis e valores numéricos, normalização de texto vazio, nulos inválidos e preservação do DataFrame de entrada.
