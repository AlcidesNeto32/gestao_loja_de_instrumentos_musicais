-- Etapa 3 — Consultas analíticas da loja de instrumentos.
-- Todas as análises de venda consideram somente pedidos pagos.

-- 1. Faturamento por mês
-- Responde: quanto a loja faturou em cada mês, para acompanhar a evolução das vendas?
SELECT date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date AS mes,
       SUM(ip.quantidade * ip.preco_unitario) AS faturamento
FROM pedidos AS p
JOIN itens_pedido AS ip ON ip.pedido_id = p.id
WHERE p.status = 'pago'
GROUP BY date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date
ORDER BY mes;

-- Validação: deve haver no máximo 24 meses (jan/2024 a dez/2025); confira um mês
-- manualmente somando quantidade * preço dos itens dos pedidos pagos daquele mês.


-- 2. Ticket médio por mês
-- Responde: qual foi o valor médio de cada pedido pago em cada mês?
WITH totais_pedido AS (
    SELECT p.id AS pedido_id,
           date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date AS mes,
           SUM(ip.quantidade * ip.preco_unitario) AS total
    FROM pedidos AS p
    JOIN itens_pedido AS ip ON ip.pedido_id = p.id
    WHERE p.status = 'pago'
    GROUP BY p.id, date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date
)
SELECT mes,
       AVG(total) AS ticket_medio,
       COUNT(*) AS pedidos_pagos
FROM totais_pedido
GROUP BY mes
ORDER BY mes;

-- Validação: em cada mês, ticket_medio * pedidos_pagos deve ser aproximadamente
-- igual ao faturamento mensal da consulta 1 (diferenças possíveis por arredondamento).


-- 3. Dez produtos mais vendidos
-- Responde: quais produtos venderam mais unidades no período analisado?
SELECT pr.id AS produto_id,
       pr.sku,
       pr.nome,
       SUM(ip.quantidade) AS unidades_vendidas,
       SUM(ip.quantidade * ip.preco_unitario) AS faturamento
FROM pedidos AS p
JOIN itens_pedido AS ip ON ip.pedido_id = p.id
JOIN produtos AS pr ON pr.id = ip.produto_id
WHERE p.status = 'pago'
GROUP BY pr.id, pr.sku, pr.nome
ORDER BY unidades_vendidas DESC, pr.sku
LIMIT 10;

-- Validação: confirme que o resultado tem até 10 linhas e que unidades_vendidas
-- está em ordem decrescente; compare o primeiro produto com a soma direta de seus itens.


-- 4. Margem de lucro por categoria
-- Responde: qual percentual da receita dos produtos vendidos fica como margem bruta por categoria?
SELECT c.id AS categoria_id,
       c.nome AS categoria,
       SUM(ip.quantidade * ip.preco_unitario) AS receita,
       SUM(ip.quantidade * pr.custo_unitario) AS custo,
       SUM(ip.quantidade * (ip.preco_unitario - pr.custo_unitario)) AS lucro_bruto,
       ROUND(
           100.0 * SUM(ip.quantidade * (ip.preco_unitario - pr.custo_unitario))
           / NULLIF(SUM(ip.quantidade * ip.preco_unitario), 0),
           2
       ) AS margem_percentual
FROM pedidos AS p
JOIN itens_pedido AS ip ON ip.pedido_id = p.id
JOIN produtos AS pr ON pr.id = ip.produto_id
JOIN categorias AS c ON c.id = pr.categoria_id
WHERE p.status = 'pago'
GROUP BY c.id, c.nome
ORDER BY margem_percentual DESC;

-- Validação: lucro_bruto deve ser receita - custo e margem_percentual deve ser
-- 100 * lucro_bruto / receita; a consulta usa o custo atual cadastrado no produto.


-- 5. Clientes que mais compram
-- Responde: quais clientes geraram maior faturamento em pedidos pagos?
SELECT cl.id AS cliente_id,
       cl.nome,
       cl.cidade,
       cl.estado,
       COUNT(DISTINCT p.id) AS pedidos_pagos,
       SUM(ip.quantidade * ip.preco_unitario) AS total_comprado
FROM clientes AS cl
JOIN pedidos AS p ON p.cliente_id = cl.id
JOIN itens_pedido AS ip ON ip.pedido_id = p.id
WHERE p.status = 'pago'
GROUP BY cl.id, cl.nome, cl.cidade, cl.estado
ORDER BY total_comprado DESC, pedidos_pagos DESC
LIMIT 20;

-- Validação: os totais do cliente no topo devem bater com a soma dos itens pagos
-- associados a ele; pedidos_pagos conta pedidos distintos, não linhas de item.


-- 6. Produtos com estoque abaixo de um mínimo
-- O mínimo operacional de exemplo é 10 unidades e o saldo é calculado pelo histórico.
-- Responde: quais produtos precisam de reposição por estarem abaixo do mínimo definido?
WITH saldo_estoque AS (
    SELECT pr.id AS produto_id,
           COALESCE(SUM(CASE WHEN me.tipo = 'entrada' THEN me.quantidade
                             WHEN me.tipo = 'saida' THEN -me.quantidade END), 0) AS saldo
    FROM produtos AS pr
    LEFT JOIN movimentacoes_estoque AS me ON me.produto_id = pr.id
    GROUP BY pr.id
)
SELECT pr.id AS produto_id,
       pr.sku,
       pr.nome,
       se.saldo,
       10 AS estoque_minimo
FROM saldo_estoque AS se
JOIN produtos AS pr ON pr.id = se.produto_id
WHERE se.saldo < 10
ORDER BY se.saldo, pr.sku;

-- Validação: recalcule o saldo de um SKU somando entradas e subtraindo saídas;
-- produtos sem movimentações devem aparecer com saldo zero.


-- 7. Giro de estoque por categoria
-- Definição: giro = unidades vendidas no período / estoque médio aproximado.
-- O estoque médio é a média dos saldos no início e no fim do período (2024-2025).
-- Responde: quantas vezes o estoque médio de cada categoria foi vendido no período?
WITH movimentos_por_dia AS (
    SELECT me.produto_id,
           (me.ocorrido_em AT TIME ZONE 'UTC')::date AS dia,
           SUM(CASE WHEN me.tipo = 'entrada' THEN me.quantidade
                    ELSE -me.quantidade END) AS variacao
    FROM movimentacoes_estoque AS me
    WHERE me.ocorrido_em < TIMESTAMPTZ '2026-01-01 00:00:00+00'
    GROUP BY me.produto_id, (me.ocorrido_em AT TIME ZONE 'UTC')::date
),
saldos_periodo AS (
    SELECT pr.id AS produto_id,
           COALESCE(SUM(mpd.variacao) FILTER (WHERE mpd.dia < DATE '2024-01-01'), 0) AS saldo_inicio,
           COALESCE(SUM(mpd.variacao), 0) AS saldo_fim
    FROM produtos AS pr
    LEFT JOIN movimentos_por_dia AS mpd ON mpd.produto_id = pr.id
    GROUP BY pr.id
),
vendido_categoria AS (
    SELECT pr.categoria_id,
           SUM(ip.quantidade) AS unidades_vendidas
    FROM pedidos AS p
    JOIN itens_pedido AS ip ON ip.pedido_id = p.id
    JOIN produtos AS pr ON pr.id = ip.produto_id
    WHERE p.status = 'pago'
      AND p.criado_em >= TIMESTAMPTZ '2024-01-01 00:00:00+00'
      AND p.criado_em < TIMESTAMPTZ '2026-01-01 00:00:00+00'
    GROUP BY pr.categoria_id
)
SELECT c.nome AS categoria,
       COALESCE(vc.unidades_vendidas, 0) AS unidades_vendidas,
       AVG((sp.saldo_inicio + sp.saldo_fim) / 2.0) AS estoque_medio_unidades,
       ROUND(COALESCE(vc.unidades_vendidas, 0)::numeric
             / NULLIF(AVG((sp.saldo_inicio + sp.saldo_fim) / 2.0), 0), 2) AS giro
FROM categorias AS c
JOIN produtos AS pr ON pr.categoria_id = c.id
JOIN saldos_periodo AS sp ON sp.produto_id = pr.id
LEFT JOIN vendido_categoria AS vc ON vc.categoria_id = c.id
GROUP BY c.id, c.nome, vc.unidades_vendidas
ORDER BY giro DESC NULLS LAST;

-- Validação: o giro deve ser unidades_vendidas / estoque_medio_unidades; investigue
-- categorias com estoque médio zero (giro NULL) ou saldo final negativo.


-- 8. Ranking de produtos dentro de cada categoria (window function)
-- Responde: qual é a posição de cada produto na sua categoria, ordenada pelas unidades vendidas?
WITH vendas_produto AS (
    SELECT c.id AS categoria_id,
           c.nome AS categoria,
           pr.id AS produto_id,
           pr.sku,
           pr.nome AS produto,
           COALESCE(SUM(CASE WHEN p.id IS NOT NULL THEN ip.quantidade ELSE 0 END), 0) AS unidades_vendidas
    FROM categorias AS c
    JOIN produtos AS pr ON pr.categoria_id = c.id
    LEFT JOIN itens_pedido AS ip ON ip.produto_id = pr.id
    LEFT JOIN pedidos AS p ON p.id = ip.pedido_id AND p.status = 'pago'
    GROUP BY c.id, c.nome, pr.id, pr.sku, pr.nome
)
SELECT categoria,
       produto,
       sku,
       unidades_vendidas,
       RANK() OVER (PARTITION BY categoria_id ORDER BY unidades_vendidas DESC) AS ranking_categoria
FROM vendas_produto
ORDER BY categoria, ranking_categoria, sku;

-- Validação: o ranking reinicia em cada categoria; produtos empatados em unidades
-- recebem a mesma posição. Compare o ranking 1 com a consulta 3 dentro da categoria.


-- 9. Crescimento mensal do faturamento com LAG
-- Responde: como o faturamento mudou em relação ao mês anterior, em valor e percentual?
WITH meses AS (
    SELECT generate_series(DATE '2024-01-01', DATE '2025-12-01', INTERVAL '1 month')::date AS mes
),
faturamento_mensal AS (
    SELECT date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date AS mes,
           SUM(ip.quantidade * ip.preco_unitario) AS faturamento
    FROM pedidos AS p
    JOIN itens_pedido AS ip ON ip.pedido_id = p.id
    WHERE p.status = 'pago'
    GROUP BY date_trunc('month', p.criado_em AT TIME ZONE 'UTC')::date
),
serie_completa AS (
    SELECT m.mes, COALESCE(f.faturamento, 0) AS faturamento
    FROM meses AS m
    LEFT JOIN faturamento_mensal AS f ON f.mes = m.mes
),
com_mes_anterior AS (
    SELECT mes,
           faturamento,
           LAG(faturamento) OVER (ORDER BY mes) AS faturamento_mes_anterior
    FROM serie_completa
)
SELECT mes,
       faturamento,
       faturamento_mes_anterior,
       faturamento - faturamento_mes_anterior AS variacao_absoluta,
       ROUND(100.0 * (faturamento - faturamento_mes_anterior)
             / NULLIF(faturamento_mes_anterior, 0), 2) AS crescimento_percentual
FROM com_mes_anterior
ORDER BY mes;

-- Validação: devem sair 24 meses; janeiro/2024 não tem comparação e deve ter
-- crescimento NULL. Confira os demais subtraindo faturamentos da consulta 1;
-- meses sem vendas aparecem com faturamento zero.
