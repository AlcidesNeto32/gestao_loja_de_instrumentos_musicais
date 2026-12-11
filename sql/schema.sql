-- Esquema relacional da loja de instrumentos musicais.
-- Executar em um banco PostgreSQL vazio.

CREATE TABLE categorias (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome VARCHAR(80) NOT NULL UNIQUE,
    descricao TEXT
);

CREATE TABLE fornecedores (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(254) UNIQUE,
    telefone VARCHAR(30),
    ativo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE produtos (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    categoria_id BIGINT NOT NULL REFERENCES categorias(id),
    fornecedor_id BIGINT NOT NULL REFERENCES fornecedores(id),
    sku VARCHAR(40) NOT NULL UNIQUE,
    nome VARCHAR(160) NOT NULL,
    preco_venda NUMERIC(12, 2) NOT NULL CHECK (preco_venda > 0),
    custo_unitario NUMERIC(12, 2) NOT NULL CHECK (custo_unitario > 0),
    ativo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE clientes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(254) UNIQUE,
    cidade VARCHAR(100),
    estado CHAR(2),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pedidos (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    cliente_id BIGINT NOT NULL REFERENCES clientes(id),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'pendente'
        CHECK (status IN ('pendente', 'pago', 'cancelado'))
);

CREATE TABLE itens_pedido (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pedido_id BIGINT NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    produto_id BIGINT NOT NULL REFERENCES produtos(id),
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario NUMERIC(12, 2) NOT NULL CHECK (preco_unitario > 0),
    UNIQUE (pedido_id, produto_id)
);

CREATE TABLE movimentacoes_estoque (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    produto_id BIGINT NOT NULL REFERENCES produtos(id),
    tipo VARCHAR(10) NOT NULL CHECK (tipo IN ('entrada', 'saida')),
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    ocorrido_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    motivo VARCHAR(120) NOT NULL,
    item_pedido_id BIGINT REFERENCES itens_pedido(id),
    CHECK (
        (tipo = 'saida' AND item_pedido_id IS NOT NULL)
        OR (tipo = 'entrada' AND item_pedido_id IS NULL)
    )
);

-- Índices para FKs consultadas e filtros frequentes.
CREATE INDEX idx_produtos_categoria_id ON produtos(categoria_id);
CREATE INDEX idx_produtos_fornecedor_id ON produtos(fornecedor_id);
CREATE INDEX idx_pedidos_cliente_data ON pedidos(cliente_id, criado_em);
CREATE INDEX idx_itens_pedido_produto ON itens_pedido(produto_id);
CREATE INDEX idx_movimentacoes_produto_data
    ON movimentacoes_estoque(produto_id, ocorrido_em);
CREATE INDEX idx_movimentacoes_item_pedido
    ON movimentacoes_estoque(item_pedido_id)
    WHERE item_pedido_id IS NOT NULL;
