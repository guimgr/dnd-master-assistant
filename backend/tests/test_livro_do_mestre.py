"""Regras de leitura do Livro do Mestre, com texto inventado, e conferência do PDF de verdade."""

import hashlib
from collections import Counter

import pytest

from app.core.config import Settings
from ingestion.dmg import livro as dmg
from ingestion.dmg.registros import ITEM, _hazards, _items, _poisons, rarities
from ingestion.dmg.validacao import EXPECTED, _check_budget, _check_items, _check_rolls
from ingestion.estrutura import build_tree
from ingestion.layout import Heading, Paragraph, Table
from ingestion.livro import Source
from ingestion.pdf import PdfBook


def heading(level, text):
    return Heading(level, text, 10, 0, 0)


def text(content):
    return Paragraph(content, 10, "paragrafo", 10)


def table(title, columns, *rows):
    return Table(title, columns, [list(row) for row in rows], 10)


def items_tree(kind, listed="Comuns"):
    return build_tree([
        heading(1, "Itens Mágicos de A a Z"),
        heading(4, "Colher de Sopa"),
        text(f"*{kind}*"),
        text("Mexe a sopa sozinha."),
        heading(1, "Tabelas"),
        table(f"Arcanos — {listed}", ["1d100", "Item"], ["01-00", "Colher da Sopa (de pau)"]),
    ])  # fmt: skip


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("comum", ["Comum"]),
        ("incomum (+1), raro (+2) ou muito raro (+3)", ["Incomum", "Raro", "Muito raro"]),
        ("raridade variável", []),
    ],
)
def test_rarities(printed, expected):
    assert rarities(printed) == expected


def test_item_line():
    match = ITEM.match("Arma (colher ou garfo), rara (requer sintonização por um mago)")
    assert match.groupdict() == {
        "category": "Arma",
        "subtype": "colher ou garfo",
        "rarity": "rara",
        "attunement": " (requer sintonização por um mago)",
        "requirement": "um mago",
    }


def test_item_agrees_with_the_random_table():
    root = items_tree("Item maravilhoso, comum")
    items = list(_items(root))
    assert [item.key for item in items] == ["dmg:item_magico:colher-de-sopa"]
    assert _check_items(root, items) == []
    assert items[0].problems == []


def test_item_with_another_rarity_needs_review():
    root = items_tree("Item maravilhoso, raro (requer sintonização)")
    items = list(_items(root))
    _check_items(root, items)
    assert items[0].content.sintonizacao
    assert items[0].problems == [("raridades", "raro", "Comum (tabelas)")]


def test_hazard_with_two_severities():
    root = build_tree([
        heading(2, "Exemplos de Perigos"),
        heading(4, "Panela Quente"),
        text("*Perigo mortal (níveis 1 a 4) ou perigo incômodo (níveis 5 a 10)*"),
    ])  # fmt: skip
    (hazard,) = _hazards(root)
    assert [(s.gravidade, s.nivel_minimo, s.nivel_maximo) for s in hazard.content.gravidades] == [
        ("mortal", 1, 4), ("incômoda", 5, 10),
    ]  # fmt: skip


def test_poison_price_comes_from_the_title():
    root = build_tree([
        heading(2, "Exemplos de Venenos"),
        heading(4, "Leite Azedo (1.500 PO)"),
        text("*Veneno de ingestão*"),
    ])  # fmt: skip
    (poison,) = _poisons(root)
    assert (poison.name, poison.content.custo_pc) == ("Leite Azedo", 150_000)


@pytest.mark.parametrize(
    ("columns", "rows", "complete"),
    [
        (["1d4", "Pão"], [["1-2", "Broa"], ["3-4", "Sonho"]], True),
        (["1d4", "Pão"], [["1-2", "Broa"], ["4", "Sonho"]], False),
        (["1d100", "Pão"], [["01-50", "Broa"], ["51-00", "Sonho"]], True),
        (["1d4", "Pão", "1d4", "Bolo"], [["1", "A", "3", "C"], ["2", "B", "4", "D"]], True),
        (["1d4", "1d4", "Pão"], [["1-2", "1-3", "A"], ["3-4", "4", "B"]], True),
        (["1d12", "Pão"], [["4 ou menos", "Broa"], ["5-12", "Sonho"]], True),
    ],
)
def test_rolls_cover_the_whole_die(columns, rows, complete):
    assert (_check_rolls(table("Pães", columns, *rows)) == []) is complete


def test_budget_must_grow():
    rows = [[str(n), str(n * 10), str(n * 20), str(n * 30)] for n in range(1, 21)]
    title, columns = "Provisão de XP por Personagem", ["Nível", "Baixa", "Moderada", "Alta"]
    assert _check_budget(build_tree([heading(1, "XP"), table(title, columns, *rows)])) == []
    rows[4][2] = "10"
    assert _check_budget(build_tree([heading(1, "XP"), table(title, columns, *rows)]))


# O PDF de verdade. Só roda onde o livro e a leitura conferida existem em data/livros.


@pytest.fixture(scope="module")
def book():
    folder = Settings(_env_file=None).books_dir
    if (folder / "dmg.json.gz").is_file():
        for path in sorted(folder.glob("*.[pP][dD][fF]")):
            pdf = PdfBook(path)
            try:
                if dmg.recognizes(pdf):
                    digest = hashlib.sha256(path.read_bytes()).hexdigest()
                    return dmg.read_source(Source(pdf, path, digest, folder))
            finally:
                pdf.close()
    pytest.skip("Livro do Mestre não está em data/livros")


def test_book_has_no_problems(book):
    assert book.problems == []
    assert not [record.key for record in book.records if record.problems]
    assert Counter(record.category for record in book.records) == EXPECTED


@pytest.mark.parametrize(
    ("key", "page"),
    [
        ("dmg:item_magico:varinha-de-orcus", 320),
        ("dmg:instalacao_bastiao:estufa", 341),
        ("dmg:perigo:bolor-amarelo", 85),
        ("dmg:equipamento_cerco:ariete", 68),
    ],
)
def test_printed_pages(book, key, page):
    record = next(record for record in book.records if record.key == key)
    assert record.page - book.page_offset == page


def test_encounter_budget(book):
    """Livro do Mestre, p. 115."""
    tables = [t for t in book.root.tables() if t.title == "Provisão de XP por Personagem"]
    assert tables[0].rows[0] == ["1", "50", "75", "100"]
    assert len(tables[0].rows) == 20
