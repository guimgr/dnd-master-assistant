"""Confere a importação do PDF de verdade. Só roda onde o livro existe em data/livros."""

from collections import Counter

import pytest

from app.core.config import Settings
from ingestion.pdf import PdfBook
from ingestion.phb import livro as phb


@pytest.fixture(scope="module")
def book():
    for path in sorted(Settings(_env_file=None).books_dir.glob("*.[pP][dD][fF]")):
        pdf = PdfBook(path)
        try:
            if phb.recognizes(pdf):
                return phb.read(list(pdf.pages()))
        finally:
            pdf.close()
    pytest.skip("Livro do Jogador não está em data/livros")


def test_counts_match_the_book(book):
    assert Counter(record.category for record in book.records) == {
        "classe": 12,
        "subclasse": 48,
        "opcao_classe": 58,
        "especie": 10,
        "antecedente": 16,
        "talento": 75,
        "magia": 391,
        "condicao": 15,
        "glossario": 139,
        "equipamento": 199,
        "criatura": 66,
    }


def test_keys_are_unique(book):
    keys = [record.key for record in book.records]
    assert len(keys) == len(set(keys))


def test_footer_numbers_match_the_offset(book):
    assert not [problem for problem in book.problems if "rodapé" in problem]


@pytest.mark.parametrize(
    ("key", "page"),
    [
        ("phb:magia:bola-de-fogo", 248),
        ("phb:criatura:tigre", 358),
        ("phb:classe:mago", 146),
    ],
)
def test_printed_pages(book, key, page):
    record = next(record for record in book.records if record.key == key)
    assert record.page - book.page_offset == page


def test_known_values(book):
    records = {record.key: record.content for record in book.records}
    fireball = records["phb:magia:bola-de-fogo"]  # Livro do Jogador, p. 248
    assert (fireball.circulo, fireball.escola, fireball.alcance) == (3, "Evocação", "45 metros")
    assert fireball.classes == ["Feiticeiro", "Mago"]
    wizard = records["phb:classe:mago"]  # Livro do Jogador, p. 146
    assert wizard.dado_vida == 6 and len(wizard.progressao.linhas) == 20


def test_only_what_the_book_does_not_settle_is_pending(book):
    pending = {(record.name, field) for record in book.records for field, *_ in record.problems}
    assert pending == {
        ("Consagrar", "escola"),
        ("Esfera Flamejante", "escola"),
        ("Favor Divino", "escola"),
        ("Manto do Cruzado", "escola"),
        ("Saca", "custo"),
    }
    assert not [problem for problem in book.problems if "decisão" in problem]
