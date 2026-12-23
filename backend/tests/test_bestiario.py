"""Leitura das fichas de criatura para o Bestiário e o combate. Os textos são inventados."""

from dataclasses import replace

import pytest

from app.rules_engine.base import Ref
from app.services.bestiario import counters, from_book, kind_of, list_monsters, sizes_of
from tests.regras_ficticias import Catalogo, criatura


def acao(nome, texto="Dói.", secao="Traços"):
    return {"nome": nome, "texto": texto, "secao": secao}


@pytest.mark.parametrize(
    ("descricao", "tipo", "tamanhos"),
    [
        ("Fera Pequena, sem alinhamento", "Fera", ["Pequeno"]),
        ("Humanoide Médio ou Pequeno, neutro", "Humanoide", ["Médio", "Pequeno"]),
        ("Enxame Grande de Feras Minúsculas, sem alinhamento", "Fera", ["Grande"]),
        ("Morto-vivo Enorme, caótico e mau", "Morto-vivo", ["Enorme"]),
        ("Monstruosidade Colossal (titã), leal", "Monstruosidade", ["Colossal"]),
        ("Ínfero Médio (demônio), caótico e mau", "Ínfero", ["Médio"]),
    ],
)
def test_kind_and_size(descricao, tipo, tamanhos):
    assert (kind_of(descricao), sizes_of(descricao)) == (tipo, tamanhos)


def test_counters():
    """Usos por dia, recarga e ações lendárias, como o livro escreve (Monstros, p. 9-10)."""
    lidos = counters(
        [
            acao("Teimosia Lendária (3/dia, ou 4/dia no covil)"),
            acao("Bafo Azedo (recarga 5–6)", secao="Ações"),
            acao("Grito (2/dia)", secao="Ações"),
            acao("Conjuração", "Magias:\n\n**À vontade:** *Luz*\n\n**1/dia cada:** *voo*, *Bola "
                               "de Fogo* (nível 5, na mão)", "Ações"),
            acao("Mordida", "Causa 3 de dano, 2/dia não é um limite aqui.", "Ações"),
            acao("", "Usos de Ação Lendária: 3 (4 no covil). Depois do turno de outro.",
                 "Ações Lendárias"),
        ]
    )  # fmt: skip
    assert [(item.nome, item.total, item.volta) for item in lidos] == [
        ("Teimosia Lendária (4 no covil)", 3, "manual"),
        ("Bafo Azedo (recarga 5–6)", 1, "manual"),
        ("Grito", 2, "manual"),
        ("Voo", 1, "manual"),
        ("Bola de Fogo (nível 5, na mão)", 1, "manual"),
        ("Ações lendárias (4 no covil)", 3, "turno"),
    ]


def test_defenses_use_the_names_of_the_combat():
    dados = from_book(
        criatura("x", "X", "7 (2d4 + 2)", Resistências="Contundente, cortante, ígneo (à noite)",
                 Imunidades="Venenoso; agarrado, envenenado")
    ).dados  # fmt: skip
    assert dados.resistencias == ["Contundente", "Cortante"]
    assert dados.imunidades == ["Venenoso", "Imobilizado", "Envenenado"]


def test_same_animal_in_two_books_appears_once():
    antigo = criatura("lobo", "Lobo", "11 (2d8 + 2)")
    novo = replace(
        criatura("lobo", "Lobo", "11 (2d8 + 2)", Habitat="colina, planície", Tesouro="nenhum"),
        chave="mm:criatura:lobo",
        ref=Ref("mm", 363),
    )
    [linha] = list_monsters(Catalogo([antigo, novo, criatura("so", "Só Aqui", "1 (1d4)")]))[:1]
    assert (linha.chave, linha.tipo, linha.habitats) == (novo.chave, "Fera", ["Colina", "Planície"])
    assert len(list_monsters(Catalogo([antigo, novo]))) == 1
