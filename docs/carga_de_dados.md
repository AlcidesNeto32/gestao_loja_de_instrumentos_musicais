# Etapa 2 — Carga de dados fictícios

O script `scripts/gerar_dados.py` gera dados reproduzíveis usando Faker e uma seed fixa (`20261211`): 6 categorias, 15 fornecedores, 60 produtos, 300 clientes e 2.400 pedidos entre 1º de janeiro de 2024 e 31 de dezembro de 2025. Há mais pedidos em novembro e dezembro. Os preços variam por categoria e o preço de venda fica acima do custo.

Os pedidos têm status pago, pendente ou cancelado. Apenas pedidos pagos baixam estoque. O histórico começa com uma compra inicial para cada produto e inclui reposições de fornecedores quando necessário. As entradas antecedem as saídas que atendem; cada saída aponta ao item do pedido que a gerou. O script valida quantidades, preços, datas, unicidade de produtos por pedido e saldo não negativo antes de conectar ao banco. Toda a carga ocorre em uma transação: se houver erro, o PostgreSQL desfaz a carga.

## Como executar

Na raiz do repositório:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edite `.env` com host, porta, nome do banco, usuário e senha do PostgreSQL. Crie um banco vazio e aplique o esquema:

```bash
createdb musica_vendas_estoque
psql -d musica_vendas_estoque -f sql/schema.sql
python scripts/gerar_dados.py
```

O script também exige que as tabelas do projeto estejam vazias e cancela a execução sem inserir nada se encontrar registros. Não execute novamente sobre uma carga existente. Para recomeçar em um ambiente descartável, recrie o banco e aplique o esquema novamente.

Variáveis reconhecidas em `.env`: `PGHOST`, `PGPORT` (opcional, padrão `5432`), `PGDATABASE`, `PGUSER` e `PGPASSWORD`. Não compartilhe nem versione o arquivo `.env`.
