#!/usr/bin/env python3
"""Gera e carrega dados fictícios reproduzíveis para a loja de instrumentos."""

from __future__ import annotations

import os
import random
import sys
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from faker import Faker


SEED = 20261211
TOTAL_PRODUTOS = 60
TOTAL_FORNECEDORES = 15
TOTAL_CLIENTES = 300
TOTAL_PEDIDOS = 2400
INICIO = date(2024, 1, 1)
FIM = date(2025, 12, 31)

CATEGORIAS = {
    "Violões e cordas": ("violão", Decimal("180"), Decimal("3200")),
    "Teclados": ("teclado", Decimal("500"), Decimal("8500")),
    "Baterias e percussão": ("bateria", Decimal("120"), Decimal("11000")),
    "Áudio e amplificação": ("amplificador", Decimal("150"), Decimal("9000")),
    "Acessórios": ("acessório", Decimal("12"), Decimal("900")),
    "Sopro": ("instrumento de sopro", Decimal("140"), Decimal("6200")),
}

NOMES_PRODUTOS = {
    "Violões e cordas": ["Violão acústico", "Violão elétrico", "Guitarra", "Baixo", "Ukulele", "Encordoamento"],
    "Teclados": ["Teclado arranjador", "Piano digital", "Controlador MIDI", "Sintetizador", "Pedal sustain"],
    "Baterias e percussão": ["Bateria acústica", "Bateria eletrônica", "Cajón", "Pandeiro", "Baqueta"],
    "Áudio e amplificação": ["Amplificador", "Caixa ativa", "Mesa de som", "Microfone", "Fone de estúdio"],
    "Acessórios": ["Cabo P10", "Correia", "Suporte", "Afinador", "Pedal de efeito", "Estante"],
    "Sopro": ["Flauta", "Saxofone", "Clarinete", "Trompete", "Gaita"],
}

CIDADES_PE = [
    ("Recife", "PE"), ("Olinda", "PE"), ("Jaboatão dos Guararapes", "PE"),
    ("Caruaru", "PE"), ("Petrolina", "PE"), ("Paulista", "PE"),
    ("Camaragibe", "PE"), ("Garanhuns", "PE"), ("Vitória de Santo Antão", "PE"),
    ("Igarassu", "PE"), ("Arcoverde", "PE"), ("Serra Talhada", "PE"),
]
CIDADES_OUTROS_ESTADOS = [
    ("João Pessoa", "PB"), ("Maceió", "AL"), ("Natal", "RN"), ("Fortaleza", "CE"),
    ("Salvador", "BA"), ("São Paulo", "SP"), ("Rio de Janeiro", "RJ"),
    ("Belo Horizonte", "MG"), ("Brasília", "DF"), ("Curitiba", "PR"),
]


def dinheiro(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"))


def moeda_aleatoria(rng: random.Random, minimo: Decimal, maximo: Decimal) -> Decimal:
    centavos = rng.randint(int(minimo * 100), int(maximo * 100))
    return Decimal(centavos) / 100


def momento_utc(dia: date, hora: int, minuto: int = 0) -> datetime:
    return datetime.combine(dia, time(hora, minuto), tzinfo=timezone.utc)


def data_pedido(rng: random.Random) -> date:
    """Amostra dias com volume de novembro/dezembro aproximadamente dobrado."""
    dias = (FIM - INICIO).days + 1
    pesos = []
    for deslocamento in range(dias):
        dia = INICIO + timedelta(days=deslocamento)
        sazonal = 2.15 if dia.month in (11, 12) else 1.0
        pesos.append(sazonal * (1.12 if dia.weekday() in (5, 6) else 1.0))
    escolhido = rng.choices(range(dias), weights=pesos, k=1)[0]
    return INICIO + timedelta(days=escolhido)


def gerar_dados():
    rng = random.Random(SEED)
    fake = Faker("pt_BR")
    Faker.seed(SEED)
    fake.seed_instance(SEED)

    categorias = list(CATEGORIAS)
    fornecedores = []
    for i in range(TOTAL_FORNECEDORES):
        nome = f"{fake.company()[:125]} {i + 1:02d}"
        fornecedores.append((nome, f"fornecedor{i + 1:02d}@example.com", fake.phone_number()[:30], True))

    produtos = []
    for i in range(TOTAL_PRODUTOS):
        categoria = categorias[i % len(categorias)]
        nome_base, custo_min, custo_max = CATEGORIAS[categoria]
        custo = dinheiro(moeda_aleatoria(rng, custo_min, custo_max))
        margem = rng.uniform(1.25, 1.85 if categoria != "Acessórios" else 2.1)
        venda = dinheiro(custo * Decimal(str(margem)))
        nome_modelo = rng.choice(NOMES_PRODUTOS[categoria])
        nome = f"{nome_modelo} {fake.color_name()} {i + 1:02d}"[:160]
        produtos.append((categoria, (i % TOTAL_FORNECEDORES) + 1, f"MUS-{i + 1:04d}", nome, venda, custo, True))

    clientes = []
    for i in range(TOTAL_CLIENTES):
        if i < 220:
            cidade, estado = rng.choice(CIDADES_PE)
        else:
            cidade, estado = rng.choice(CIDADES_OUTROS_ESTADOS)
        clientes.append((fake.name()[:150], f"cliente{i + 1:03d}@example.com", cidade, estado,
                         momento_utc(INICIO - timedelta(days=rng.randint(0, 730)), 12)))

    pedidos = []
    estoque_eventos = []
    saldos = defaultdict(int)
    # Compra inicial suficiente para começar o histórico sem saldo negativo.
    for produto_id in range(1, TOTAL_PRODUTOS + 1):
        quantidade = rng.randint(18, 35)
        estoque_eventos.append((produto_id, "entrada", quantidade, momento_utc(INICIO - timedelta(days=1), 8),
                                f"Compra inicial - {fornecedores[(produto_id - 1) % TOTAL_FORNECEDORES][0]}", None))
        saldos[produto_id] += quantidade

    for pedido_num in range(TOTAL_PEDIDOS):
        dia = data_pedido(rng)
        criado_em = momento_utc(dia, rng.randint(8, 21), rng.randint(0, 59))
        cliente_id = rng.randint(1, TOTAL_CLIENTES)
        status = rng.choices(["pago", "pendente", "cancelado"], weights=[92, 5, 3], k=1)[0]
        itens = []
        quantidade_itens = rng.choices([1, 2, 3, 4], weights=[48, 32, 15, 5], k=1)[0]
        ids_produtos = rng.sample(range(1, TOTAL_PRODUTOS + 1), quantidade_itens)
        for produto_id in ids_produtos:
            produto = produtos[produto_id - 1]
            quantidade = rng.choices([1, 2, 3], weights=[78, 19, 3], k=1)[0]
            preco = dinheiro(produto[4] * Decimal(str(rng.uniform(0.93, 1.0))))
            itens.append((produto_id, quantidade, preco))
        pedidos.append((cliente_id, criado_em, status, itens))

    # Reposições e saídas são simuladas em ordem temporal.
    for pedido_idx, pedido in sorted(enumerate(pedidos), key=lambda par: par[1][1]):
        _, criado_em, status, itens = pedido
        if status != "pago":
            continue
        for produto_id, quantidade, _ in itens:
            if saldos[produto_id] < quantidade:
                reposicao = max(20, quantidade * 8)
                fornecedor = fornecedores[(produto_id - 1) % TOTAL_FORNECEDORES][0]
                estoque_eventos.append((produto_id, "entrada", reposicao, criado_em - timedelta(hours=2),
                                        f"Reposição de compra - {fornecedor}", None))
                saldos[produto_id] += reposicao
            saldos[produto_id] -= quantidade
            estoque_eventos.append((produto_id, "saida", quantidade, criado_em,
                                    "Venda de pedido", (pedido_idx, produto_id)))

    # Ordem temporal das movimentações e desempate entrada antes da saída.
    estoque_eventos.sort(key=lambda ev: (ev[3], 0 if ev[1] == "entrada" else 1))
    return categorias, fornecedores, produtos, clientes, pedidos, estoque_eventos


def validar(categorias, fornecedores, produtos, clientes, pedidos, estoque_eventos):
    assert len(categorias) == 6
    assert len(fornecedores) == TOTAL_FORNECEDORES
    assert len(produtos) == TOTAL_PRODUTOS
    assert len(clientes) == TOTAL_CLIENTES
    assert TOTAL_PEDIDOS in range(2000, 3001)
    assert all(p[4] > p[5] > 0 for p in produtos)
    assert all(p[6] and p[2].startswith("MUS-") for p in produtos)
    assert all(c[3] in {"PE", "PB", "AL", "RN", "CE", "BA", "SP", "RJ", "MG", "DF", "PR"} for c in clientes)
    assert all(INICIO <= pedido[1].date() <= FIM for pedido in pedidos)
    assert all(len({item[0] for item in pedido[3]}) == len(pedido[3]) for pedido in pedidos)

    # Refaz a validação do saldo percorrendo o histórico cronológico.
    saldo = defaultdict(int)
    minimo = defaultdict(lambda: float("inf"))
    for produto_id, tipo, quantidade, _, _, _ in estoque_eventos:
        assert quantidade > 0 and tipo in {"entrada", "saida"}
        saldo[produto_id] += quantidade if tipo == "entrada" else -quantidade
        minimo[produto_id] = min(minimo[produto_id], saldo[produto_id])
        assert saldo[produto_id] >= 0, f"Estoque negativo para produto {produto_id}"
    assert len(estoque_eventos) > 0


def carregar():
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    obrigatorias = ["PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD"]
    faltantes = [nome for nome in obrigatorias if not os.getenv(nome)]
    if faltantes:
        raise ValueError("Variáveis ausentes no .env: " + ", ".join(faltantes))

    dados = gerar_dados()
    validar(*dados)
    categorias, fornecedores, produtos, clientes, pedidos, eventos = dados
    conn = psycopg2.connect(
        host=os.environ["PGHOST"], port=os.getenv("PGPORT", "5432"),
        dbname=os.environ["PGDATABASE"], user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"], connect_timeout=10,
    )
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("""SELECT (SELECT count(*) FROM categorias), (SELECT count(*) FROM fornecedores),
                                    (SELECT count(*) FROM produtos), (SELECT count(*) FROM clientes),
                                    (SELECT count(*) FROM pedidos), (SELECT count(*) FROM itens_pedido),
                                    (SELECT count(*) FROM movimentacoes_estoque)""")
                contagens = cur.fetchone()
                if any(contagens):
                    raise RuntimeError("As tabelas do projeto precisam estar vazias. Carga cancelada sem alterações.")

                categoria_ids = []
                for nome in categorias:
                    cur.execute("INSERT INTO categorias (nome, descricao) VALUES (%s, %s) RETURNING id",
                                (nome, f"Categoria de {nome.lower()}."))
                    categoria_ids.append(cur.fetchone()[0])
                fornecedor_ids = []
                for fornecedor in fornecedores:
                    cur.execute("""INSERT INTO fornecedores (nome, email, telefone, ativo)
                                    VALUES (%s, %s, %s, %s) RETURNING id""", fornecedor)
                    fornecedor_ids.append(cur.fetchone()[0])
                produto_ids = []
                for produto in produtos:
                    cur.execute("""INSERT INTO produtos
                                    (categoria_id, fornecedor_id, sku, nome, preco_venda, custo_unitario, ativo)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                                (categoria_ids[categorias.index(produto[0])], fornecedor_ids[produto[1] - 1], *produto[2:]))
                    produto_ids.append(cur.fetchone()[0])
                cliente_ids = []
                for cliente in clientes:
                    cur.execute("""INSERT INTO clientes (nome, email, cidade, estado, criado_em)
                                    VALUES (%s, %s, %s, %s, %s) RETURNING id""", cliente)
                    cliente_ids.append(cur.fetchone()[0])

                # Inserção pedido/item em ordem gera mapa estável para vincular saídas.
                item_ids = {}
                for pedido_idx, (cliente_id, criado_em, status, itens) in enumerate(pedidos):
                    cur.execute("INSERT INTO pedidos (cliente_id, criado_em, status) VALUES (%s, %s, %s) RETURNING id",
                                (cliente_ids[cliente_id - 1], criado_em, status))
                    pedido_id = cur.fetchone()[0]
                    for produto_id, quantidade, preco in itens:
                        cur.execute("""INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario)
                                        VALUES (%s, %s, %s, %s) RETURNING id""",
                                    (pedido_id, produto_ids[produto_id - 1], quantidade, preco))
                        item_ids[(pedido_idx, produto_id)] = cur.fetchone()[0]

                for produto_id, tipo, quantidade, ocorrido_em, motivo, origem in eventos:
                    item_id = item_ids[origem] if origem is not None else None
                    cur.execute("""INSERT INTO movimentacoes_estoque
                                    (produto_id, tipo, quantidade, ocorrido_em, motivo, item_pedido_id)
                                    VALUES (%s, %s, %s, %s, %s, %s)""",
                                (produto_ids[produto_id - 1], tipo, quantidade, ocorrido_em, motivo, item_id))
        print(f"Carga concluída: {len(produtos)} produtos, {len(fornecedores)} fornecedores, "
              f"{len(clientes)} clientes, {len(pedidos)} pedidos e {len(eventos)} movimentações.")
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        carregar()
    except (AssertionError, RuntimeError, ValueError, psycopg2.Error) as erro:
        print(f"Erro na carga: {erro}", file=sys.stderr)
        sys.exit(1)
