"""Leitura do Livro dos Monstros com fichas inventadas, e conferência do livro de verdade."""

import gzip
import hashlib
import json

import pytest

from app.core.config import Settings
from ingestion.estrutura import build_tree
from ingestion.gravacao import save
from ingestion.livro import MissingReading, Source
from ingestion.mm import livro as mm
from ingestion.mm.registros import extract
from ingestion.mm.transcricao import Transcription
from ingestion.mm.validacao import check_index, check_lists, check_numbers, proficiency
from ingestion.pdf import PdfBook

PATO = [
    "Fera Pequena, sem alinhamento", "CA 12", "Iniciativa +2 (12)", "PV 9 (2d6 + 2)",
    "Deslocamento 6 m, natação 9 m",
    "For 6 -2 -2", "Des 14 +2 +4", "Con 12 +1 +1", "Int 2 -4 -4", "Sab 12 +1 +1", "Car 7 -2 -2",
    "Perícias Percepção +3", "Sentidos Percepção passiva 13", "Idiomas Nenhum",
    "ND 1/4 (XP 50; BP +2)",
    "## Traços", "***Flutuar.*** O pato não afunda.",
    "## Ações", "***Bicada.*** *Ataque corpo a corpo:* +4, alcance 1,5 m. *Acerto:* 4 (1d4 + 2) de "
    "dano perfurante.",
]  # fmt: skip


def book_of(lines=PATO, name="Pato Bravo", page=20, types=("Pato bravo",), index=None):
    return Transcription(
        {"Pato Bravo": 17} if index is None else index,
        {
            20: [
                "# Monstros de A a Z", "## Patos", "*Aves molhadas*",
                "**Habitat:** lagoa, urbano; **Tesouro:** nenhum",
                "### Pato Bravo", "Mora na lagoa.",
                {"ficha": name, "linhas": lines, "pagina": page},
                {"tabela": "Humor", "colunas": ["1d4", "O pato..."], "linhas": [["1", "."]]},
            ],
            30: [
                "# Listas de Monstros", "## Monstros por Tipo de Criatura", "### Fera",
                *(f"• {item}" for item in types),
                "## Monstros por Nível de Desafio", "### ND 1/4", "• Pato bravo",
            ],
        },
    )  # fmt: skip


def changed(old, new):
    return [line.replace(old, new) for line in PATO]


def problems_of(lines):
    _, stat_blocks = book_of(lines).read()
    return [(where, read) for where, read, _ in check_numbers(stat_blocks[0].content)]


def test_stat_block_and_its_section():
    result = mm.read(book_of())
    [record] = result.records
    creature = record.content
    assert (record.key, record.page, record.problems) == ("mm:criatura:pato-bravo", 20, [])
    assert (creature.classe_armadura, creature.pontos_vida) == ("12", "9 (2d6 + 2)")
    assert (creature.nivel_desafio, creature.xp) == ("1/4", 50)
    assert creature.atributos["Destreza"].salvaguarda == 4
    assert [(a.secao, a.nome) for a in creature.acoes] == [
        ("Traços", "Flutuar"),
        ("Ações", "Bicada"),
    ]
    assert creature.detalhes["Habitat"] == "lagoa, urbano"
    assert creature.detalhes["Tesouro"] == "nenhum"
    assert record.section.title == "Pato Bravo"
    assert result.pages[19].printed == 17 and "Mora na lagoa." in result.pages[19].text


def test_the_library_opens_the_text_about_the_creature(client, settings):
    save(mm.read(book_of()), "abc", settings.knowledge_path)
    [row] = client.get("/api/criaturas/bestiario").json()
    record = client.get(f"/api/biblioteca/registros/{row['chave']}").json()
    assert (row["nome"], row["tipo"]) == ("Pato Bravo", "Fera")
    assert row["habitats"] == ["Lagoa", "Urbano"]
    group = record["grupo"]
    assert (group["titulo"], group["pagina"]) == ("Patos", 17)
    section = client.get(f"/api/biblioteca/secoes/{group['id']}").json()
    assert "Aves molhadas" in str(section["blocos"])


def test_page_of_a_stat_block_printed_elsewhere():
    result = mm.read(book_of(page=21, index={"Pato Bravo": 18}))
    assert result.records[0].page == 21 and result.records[0].problems == []
    assert "Pato Bravo" in result.pages[20].text


def test_line_out_of_place_is_refused():
    with pytest.raises(ValueError, match="linha inesperada"):
        mm.read(book_of([*PATO[:5], "Quack", *PATO[5:]]))


@pytest.mark.parametrize(
    ("old", "new", "where"),
    [
        ("(2d6 + 2)", "(2d6 + 5)", "pontos_vida"),  # Dados de Vida por Constituição, p. 7
        ("(2d6 + 2)", "(2d8 + 2)", "pontos_vida"),  # Dado de Vida por Tamanho, p. 7
        ("XP 50", "XP 60", "xp"),  # p. 8
        ("BP +2", "BP +3", "detalhes/ND"),  # p. 8
        ("Des 14 +2 +4", "Des 14 +2 +5", "atributos/Destreza/salvaguarda"),
        ("Iniciativa +2", "Iniciativa +3", "iniciativa"),
        ("Percepção +3", "Percepção +4", "detalhes/Perícias"),
        ("passiva 13", "passiva 12", "detalhes/Sentidos"),
        ("4 (1d4 + 2)", "7 (1d4 + 2)", "acoes/1/texto"),
    ],
)
def test_arithmetic_of_the_book(old, new, where):
    assert problems_of(PATO) == []
    assert where in [place for place, _ in problems_of(changed(old, new))]


@pytest.mark.parametrize(
    ("challenge", "bonus"), [("0", 2), ("1/8", 2), ("4", 2), ("5", 3), ("30", 9)]
)
def test_proficiency(challenge, bonus):
    """Livro dos Monstros, p. 8"""
    assert proficiency(challenge) == bonus


def test_index_and_lists_disagree():
    blocks, stat_blocks = book_of(types=["Ganso"]).read()
    root = build_tree(blocks)
    records = extract(root, stat_blocks)
    assert check_index(records, {"Ganso": 40}) == ["no índice, sem ficha: Ganso, p. 40"]
    assert check_lists(root, records) == ["Monstros por Tipo de Criatura: ganso não tem ficha"]
    assert [problem[2] for problem in records[0].problems] == [
        "ausente do índice", "ausente da lista Monstros por Tipo de Criatura"
    ]  # fmt: skip


def write_reading(folder, digest):
    source = book_of()
    data = {"sha256": digest, "indice": source.index,
            "paginas": {str(page): items for page, items in source.pages.items()}}  # fmt: skip
    (folder / "mm.json.gz").write_bytes(gzip.compress(json.dumps(data).encode()))


def test_book_needs_its_text_file(tmp_path):
    source = Source(None, tmp_path / "monstros.pdf", "abc", tmp_path)
    with pytest.raises(MissingReading, match="mm.json.gz"):
        mm.read_source(source)
    write_reading(tmp_path, "abc")
    assert mm.read_source(source).action == ""
    write_reading(tmp_path, "outra cópia")
    result = mm.read_source(source)
    assert len(result.records) == 1 and "outra cópia" in result.action


# O livro de verdade

BOOKS = Settings(_env_file=None).books_dir


@pytest.fixture(scope="module")
def book():
    for path in BOOKS.glob("*.[pP][dD][fF]") if BOOKS.is_dir() else ():
        pdf = PdfBook(path)
        try:
            if mm.recognizes(pdf):
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                return mm.read_source(Source(pdf, path, digest, BOOKS))
        except MissingReading:
            break
        finally:
            pdf.close()
    pytest.skip("o Livro dos Monstros não está em data/livros")


def test_every_stat_block_of_the_index(book):
    assert len(book.records) == 503
    assert book.problems == []
    assert [record.key for record in book.records if record.problems] == []
    assert all(record.content.detalhes.get("Habitat") for record in book.records
               if record.page < 351)  # fmt: skip


def test_misprints_use_the_number_the_book_supports(book):
    creatures = {record.key.split(":")[2]: record.content for record in book.records}
    assert creatures["arquimago"].xp == 8400
    assert creatures["espreitador-invisivel"].iniciativa == "+7 (17)"
    assert "3 (1d6)" in creatures["dragao-vermelho-filhote"].acoes[1].texto


def test_animal_repeated_from_the_players_handbook(book):
    """Livro do Jogador, p. 350: os mesmos números."""
    creatures = {record.key.split(":")[2]: record.content for record in book.records}
    crocodile = creatures["crocodilo"]
    assert (crocodile.classe_armadura, crocodile.nivel_desafio) == ("12", "1/2")
