"""Leitura de páginas montadas à mão, com texto inventado."""

import subprocess
import sys
from pathlib import Path

import pymupdf
import pytest

from ingestion.__main__ import import_book
from ingestion.fichas import read_stat_block
from ingestion.imagens import render_pages
from ingestion.layout import Box, Heading, Paragraph, Table, build_blocks, read_page
from ingestion.pdf import Fill, Line, Page, Rect, Span, fix_glyphs
from ingestion.phb.estilo import STYLE
from ingestion.texto import Vocabulary, markdown, plain

BODY, BOLD = "ScalaSans-RegularLF", "ScalaSans-BoldLF"


def line(text, x, y, font=BODY, size=9, color=0, width=None):
    box = Rect(x, y, x + (width or len(text) * 4), y + 10)
    return Line((Span(text, font, size, color, box),), box)


def fields(x, y, *parts):
    """Linha com trechos alternados: rótulo em negrito, valor normal."""
    spans, start = [], x
    for index, text in enumerate(parts):
        box = Rect(start, y, start + len(text) * 4, y + 10)
        spans.append(Span(text, BODY if index % 2 else BOLD, 9, 0, box))
        start = box.x1
    return Line(tuple(spans), Rect(x, y, start, y + 10))


def page(*lines, fills=(), number=11):
    return Page(number, 612, 792, tuple(lines), tuple(fills))


def read(*lines, fills=()):
    sheet = page(*lines, fills=fills)
    vocabulary = Vocabulary(item.text for item in lines)
    content = [(sheet, item) for item in read_page(sheet, STYLE, vocabulary)]
    return build_blocks(content, STYLE, vocabulary)


def test_private_glyphs_become_letters():
    assert fix_glyphs("\uf74d\uf761\uf767\uf769\uf761") == "Magia"


def test_columns_are_read_one_after_the_other():
    blocks = read(
        line("Coluna direita.", 330, 100),
        line("Primeira linha da esquerda", 60, 100),
        line("segue na segunda linha.", 60, 111),
    )
    assert [block.text for block in blocks] == [
        "Primeira linha da esquerda segue na segunda linha.",
        "Coluna direita.",
    ]


def test_hyphen_is_kept_only_when_the_book_uses_it():
    blocks = read(
        line("O meio-elfo acende a lanter-", 60, 100),
        line("na e chama outro meio-", 60, 111),
        line("elfo.", 60, 122),
    )
    assert blocks[0].text == "O meio-elfo acende a lanterna e chama outro meio-elfo."


def test_bullets_become_items():
    blocks = read(line("• Queijo", 60, 100), line("• Pão", 60, 111))
    assert [(block.kind, block.text) for block in blocks] == [("item", "Queijo"), ("item", "Pão")]


def test_footer_is_ignored():
    assert read(line("Capítulo 9", 60, 765)) == []


def test_table_cells_keep_their_columns():
    colors = ("d3dee5", "e9edf4")
    fills = [
        Fill(
            colors[row % 2],
            Rect(60, 120 + 14 * row, 260, 134 + 14 * row),
            (
                Rect(60, 120 + 14 * row, 160, 134 + 14 * row),
                Rect(160, 120 + 14 * row, 260, 134 + 14 * row),
            ),
        )
        for row in range(2)
    ]
    blocks = read(
        line("Item", 64, 107, BOLD),
        line("Custo", 164, 107, BOLD),
        line("Broa", 64, 122),
        line("2 PC", 164, 122),
        line("Queijo", 64, 136),
        line("5 PC", 164, 136),
        fills=fills,
    )
    [table] = [block for block in blocks if isinstance(block, Table)]
    assert table.columns == ["Item", "Custo"]
    assert table.rows == [["Broa", "2 PC"], ["Queijo", "5 PC"]]


def test_heading_level_comes_from_the_font():
    blocks = read(line("Sopa", 60, 100, "MrsEavesOT-Roman", 18), line("Ferva a água.", 60, 125))
    assert isinstance(blocks[0], Heading) and blocks[0].level == 3
    assert isinstance(blocks[1], Paragraph)


def test_markdown_escapes_asterisks():
    text = markdown([("Nota", "**"), (" 2*3 ", ""), ("fim", "*")])
    assert text == "**Nota** 2\\*3 *fim*"
    assert plain(text) == "Nota 2*3 fim"


def creature(hit_points="9 (2d8)", strength="+1"):
    lines = [
        line("Lontra de Teste", 60, 100, "ScalaSansCaps-Bold", 12),
        line("Fera Pequena, Sem Alinhamento", 60, 114, "ScalaSans-ItalLF", 9, 0x666465),
        fields(60, 128, "CA", " 12"),
        fields(200, 128, "Iniciativa", " +2 (12)"),
        fields(60, 140, "PV", f" {hit_points}"),
        fields(60, 152, "Deslocamento", " 9 m"),
        line("MOD SG", 90, 166),
        line(f"For 12 {strength} +1", 60, 178),
        line("Des 14 +2 +2", 130, 178),
        line("Con 10 +0 +0", 200, 178),
        line("Int 3 –4 –4", 60, 190),
        line("Sab 12 +1 +1", 130, 190),
        line("Car 8 –1 –1", 200, 190),
        fields(60, 206, "ND", " 1/4 (XP 50; BP +2)"),
    ]
    sheet = page(*lines)
    box = Box("ficha", "", sheet.number, lines=list(lines))
    return read_stat_block(box, sheet, STYLE, Vocabulary([]))


def test_stat_block_fields():
    result = creature()
    assert result.name == "Lontra de Teste"
    assert result.problems == []
    assert result.content.xp == 50 and result.content.nivel_desafio == "1/4"
    assert result.content.atributos["Inteligência"].modificador == -4


@pytest.mark.parametrize(
    ("changes", "field"),
    [({"hit_points": "10 (2d8)"}, "pontos_vida"), ({"strength": "+2"}, "atributos.Força")],
)
def test_stat_block_arithmetic_is_checked(changes, field):
    assert field in [problem[0] for problem in creature(**changes).problems]


# Programa de importação


@pytest.fixture
def blank_pdf(tmp_path):
    path = tmp_path / "branco.pdf"
    with pymupdf.open() as document:
        for _ in range(3):
            document.new_page(width=100, height=100)
        document.save(path)
    return path


def test_every_page_becomes_an_image(blank_pdf, tmp_path):
    render_pages(blank_pdf, 3, tmp_path / "paginas")
    images = sorted(path.name for path in (tmp_path / "paginas").iterdir())
    assert images == ["001.jpg", "002.jpg", "003.jpg"]


def test_unknown_or_broken_pdf_is_refused(blank_pdf, tmp_path, capsys):
    broken = tmp_path / "quebrado.pdf"
    broken.write_text("isto não é um PDF")
    assert not import_book(blank_pdf)
    assert not import_book(broken)
    assert not import_book(tmp_path / "ausente.pdf")
    output = capsys.readouterr().out
    assert "não reconhecido" in output and "Não foi possível abrir" in output


def test_import_command_reads_every_book(tmp_path):
    """Roda `python -m ingestion` como a pessoa roda. Falhava só no Windows, nas imagens."""
    script = Path(__file__).parents[2] / "scripts" / "testar_importacao.py"
    backend = script.parents[1] / "backend"
    subprocess.run([sys.executable, script, tmp_path], cwd=backend, check=True, timeout=300)
