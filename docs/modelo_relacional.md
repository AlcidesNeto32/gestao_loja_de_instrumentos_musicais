<<<<<<< HEAD
## Diagrama ER
=======
## Diagrama  ER
>>>>>>> b3e9fbf (feat: adicionado script para populacao da tabela, requirements.txt para instalacao de dependencias e mudanca e adicicao de documentacao)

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

## Tabelas e relacionamentos

- **categorias**: catálogo de grupos como violões, teclados e acessórios. `nome` é único para evitar duplicidade de categorias.
- **fornecedores**: empresas que abastecem a loja. E-mail é opcional, mas único quando informado. Nesta versão, cada produto aponta para um fornecedor principal.
- **produtos**: cadastro do item vendável. `categoria_id` e `fornecedor_id` são FKs obrigatórias. `sku` é único. Preço de venda e custo unitário devem ser positivos.
- **clientes**: dados básicos de quem compra. E-mail é opcional e único; clientes sem e-mail continuam permitidos.
- **pedidos**: cada pedido pertence a um cliente. O status permite distinguir pedidos pendentes, pagos e cancelados. Métricas de venda devem considerar pedidos pagos.
- **itens_pedido**: associa pedidos e produtos, resolvendo a relação muitos-para-muitos. Registra quantidade e preço unitário praticado no momento da venda, preservando o histórico de preços. O mesmo produto aparece no máximo uma vez em cada pedido; a quantidade representa unidades.
- **movimentacoes_estoque**: histórico de entradas e saídas por produto. Quantidades são armazenadas como números positivos e o tipo informa a direção. Saídas precisam apontar ao item do pedido que as originou; entradas não apontam a venda. Ajustes de inventário podem ser registrados como entrada ou saída com motivo explicativo.

As chaves estrangeiras impedem referências a categorias, fornecedores, clientes, pedidos, produtos ou itens inexistentes. `ON DELETE CASCADE` em itens só remove itens quando um pedido é removido; produtos e clientes referenciados não são apagados em cascata.

## Saldo de estoque: calcular ou armazenar?

**Calcular a partir das movimentações** mantém uma única fonte de verdade e conserva o histórico para auditoria. Evita divergência entre saldo e eventos, mas exige somar entradas e saídas nas consultas e pode ficar mais lento com um histórico muito grande.

**Guardar um saldo em `produtos`** torna a leitura imediata e simples, o que pode ajudar em sistemas com muitas consultas de estoque. Porém, cada movimentação também teria de atualizar o saldo corretamente; falhas, concorrência ou atualizações fora de transação podem deixar os valores divergentes. Se essa otimização for necessária, o saldo armazenado deve ser atualizado junto da movimentação na mesma transação e reconciliado periodicamente com o histórico.

Para este projeto de análise, o saldo será calculado pelas movimentações: é mais simples e adequado ao volume esperado, além de permitir explicar como o estoque mudou.

## SQL

O script executável está em `sql/schema.sql`.
