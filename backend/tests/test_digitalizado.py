"""Páginas digitalizadas montadas à mão, com texto inventado."""

import gzip
import json

import pytest

from ingestion.colunas import finish_tables, read_columns
from ingestion.digitalizado import BODY, HEADINGS, LEAD, NOISE, TABLE_TITLE, interpret
from ingestion.layout import Table
from ingestion.leitura import keep_reading, load_reading
from ingestion.numeros import die_of, fix_dice, repair_rolls
from ingestion.pdf import Line, Page, Raster, Rect, Span
from ingestion.texto import Vocabulary
from ingestion.titulos import title_case

SCALE = 150 / 72


def line(text, x, y, font=BODY, size=9, height=9, width=None):
    box = Rect(x, y - height, x + (width or len(text) * 4), y)
    return Line((Span(text, font, size, 0, box),), box)


def page(*lines, number=60):
    return Page(number, 612, 792, tuple(lines), ())


def blank(paint=()):
    """Folha branca, com retângulos (área, cor) pintados."""
    width, height = int(612 * SCALE), int(792 * SCALE)
    samples = bytearray(b"\xff" * (width * height * 3))
    for area, color in paint:
        left, right = int(area.x0 * SCALE), int(area.x1 * SCALE)
        for row in range(int(area.y0 * SCALE), int(area.y1 * SCALE)):
            start = (row * width + left) * 3
            samples[start : start + (right - left) * 3] = bytes(color) * (right - left)
    return Raster(width, height, width * 3, bytes(samples), SCALE)


def read(*lines, wide=(), three=False):
    sheet = page(*lines)
    vocabulary = Vocabulary(item.text for item in lines)
    return read_columns(sheet, list(lines), vocabulary, list(wide), three)


def fonts(*lines):
    return [[span.font for span in item.spans] for item in interpret(page(*lines), blank()).lines]


@pytest.mark.parametrize(
    ("read", "expected"),
    [("1dl0", "1d10"), ("TdiO", "1d10"), ("Td6", "1d6"), ("2d8", "2d8"), ("de", "de")],
)
def test_dice_misread_by_the_ocr(read, expected):
    assert fix_dice(read) == expected


def test_die_comes_from_the_header():
    assert die_of("1dl00") == 100
    assert die_of("Sabor") is None


def test_rolls_are_completed_when_only_one_answer_fits():
    assert repair_rolls(["1", "Z", "3", "4"], 4) == ["1", "2", "3", "4"]
    assert repair_rolls(["01-50", "51-7S", "76-00"], 100) == ["01-50", "51-75", "76-00"]


def test_open_ranges_are_left_alone():
    assert repair_rolls(["4 ou menos", "5-8", "9 ou mais"], 12) is None


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("O QUEIJO DO DM", "O Queijo do DM"),
        ("PNJS E SUAS CDS", "PNJs e Suas CDs"),
        ("SOPAS DE A A Z", "Sopas de A a Z"),
        ("ETAPA 1: A FARINHA", "Etapa 1: A Farinha"),
    ],
)
def test_small_capitals_become_titles(printed, expected):
    assert title_case(printed) == expected


def test_bold_opening_is_found_by_the_indent():
    assert fonts(
        line("O padeiro abre a loja cedo e vende tudo.", 60, 100),
        line("Pão Quente. Quem come fica feliz e volta", 68, 111),
        line("no dia seguinte.", 60, 122),
    ) == [[BODY], [LEAD, BODY], [BODY]]


def test_hanging_line_opens_a_list_item():
    assert fonts(
        line("Quem assa o pão. O padeiro da vila acorda", 60, 100),
        line("antes do sol.", 69, 111),
    )[0] == [LEAD, BODY]


def test_small_letters_are_noise_but_bullets_are_not():
    credit = line("Fulano de Tal", 60, 700, size=5, height=6)
    bullet = line("• três broas de milho", 60, 100, size=5, height=9)
    assert fonts(bullet, credit) == [[BODY], [NOISE]]


def test_heading_is_measured_in_the_image():
    ink = [(Rect(60 + index * 10, 90, 64 + index * 10, 100), (90, 20, 20)) for index in range(6)]
    result = interpret(page(line("PADEIR", 60, 100, height=11, width=62)), blank(ink))
    assert result.lines[0].main.font in HEADINGS.values()


def test_gray_background_becomes_a_sidebar():
    title = line("PADEIR", 72, 110, height=11, width=62)
    paint = [(Rect(50, 90, 290, 220), (240, 240, 240))]
    paint += [(Rect(72 + i * 10, 99, 76 + i * 10, 110), (90, 20, 20)) for i in range(6)]
    sheet = interpret(page(title), blank(paint))
    assert [fill.box.contains((100, 200)) for fill in sheet.fills] == [True]
    assert not interpret(page(title), blank(paint[1:])).fills


def test_columns_follow_the_page_margin():
    items = read(
        line("Coluna direita, linha um.", 302, 100),
        line("Esquerda, linha um.", 60, 100),
        line("Esquerda, linha dois.", 60, 111),
        line("Direita, linha dois.", 310, 111),
    )
    assert [item.text for item in items] == [
        "Esquerda, linha um.", "Esquerda, linha dois.",
        "Coluna direita, linha um.", "Direita, linha dois.",
    ]  # fmt: skip


def test_cells_side_by_side_become_a_table():
    rows = [
        ("1d4", "Pão"),
        ("1", "Broa de milho"),
        ("2", "Baguete"),
        ("3", "Sonho"),
        ("4", "Rosca"),
    ]
    lines = [line("PÃES DA VILA", 60, 90, font=TABLE_TITLE)]
    for index, (roll, bread) in enumerate(rows):
        lines += [line(roll, 60, 104 + index * 14), line(bread, 100, 104 + index * 14)]
    (table,) = read(*lines)
    assert table == Table("PÃES DA VILA", ["1d4", "Pão"], [list(row) for row in rows[1:]], 60)


def test_table_continues_in_the_next_column():
    first = Table("Pães", ["1d4", "Pão"], [["1", "Broa"], ["2", "Baguete"]], 60)
    second = Table("", ["1d4", "Pão"], [["3", "Sonho"], ["4", "Rosca"]], 60)
    other = Table("Bolos", ["1d4", "Bolo"], [["1", "Fubá"], ["2-4", "Cenoura"]], 60)
    sheet = page()
    result = [table for _, table in finish_tables((sheet, item) for item in (first, second, other))]
    assert [len(table.rows) for table in result] == [4, 2]


@pytest.fixture
def reading(tmp_path):
    content = {
        "livro": "dmg",
        "sha256": "abc",
        "paginas": {
            "60": {
                "linhas": {"O pao custa l PO.": "O pão custa 1 PO.", "borrão": ""},
                "niveis": {"PAES": 4},
                "acrescentar": [[60, 120, 200, "Linha que faltava."]],
                "apagar": [[300, 0, 600, 50]],
                "tabelas": [
                    {"area": [50, 200, 290, 300], "titulo": "Pães", "colunas": ["A"], "linhas": []}
                ],
                "quadros": [
                    {"area": [300, 200, 500, 300], "titulo": "", "blocos": ["• broa", "# Fim"]}
                ],
            }
        },
    }
    (tmp_path / "dmg.json.gz").write_bytes(gzip.compress(json.dumps(content).encode()))
    return load_reading(tmp_path, "dmg", "abc")


def test_checked_reading_corrects_the_page(reading):
    result = reading.correct(
        page(
            line("PAES", 60, 80),
            line("O pao custa l PO.", 60, 100),
            line("borrão", 60, 140),
            line("rótulo do desenho", 400, 30),
            line("célula lida errado", 60, 250),
        )
    )
    assert [item.text for item in result.lines] == [
        "PAES", "O pão custa 1 PO.", "Linha que faltava.",
    ]  # fmt: skip
    assert result.lines[0].main.font == HEADINGS[4]
    table, box = [item for _, item in reading.placed(60)]
    assert table.title == "Pães"
    assert [block.text for block in box.blocks] == ["broa", "Fim"]


def test_checked_reading_is_only_for_its_own_pdf(reading, tmp_path):
    assert load_reading(tmp_path, "dmg", "outro") is None
    assert load_reading(tmp_path, "mm", "abc") is None


def test_reading_is_found_under_the_names_browsers_give(tmp_path):
    content = json.dumps({"livro": "dmg", "sha256": "abc", "paginas": {}}).encode()
    folder = tmp_path / "livros"
    for index, (name, data) in enumerate(
        [("dmg.json (1).gz", gzip.compress(content)), ("dmg.json", content)]
    ):
        downloaded = tmp_path / name
        downloaded.write_bytes(data)
        target = folder / str(index)
        keep_reading(downloaded, target)
        keep_reading(downloaded, target)
        assert len(list(target.iterdir())) == 1
        assert load_reading(target, "dmg", "abc") is not None


def test_damaged_reading_is_ignored_and_never_overwritten(tmp_path):
    folder = tmp_path / "livros"
    folder.mkdir()
    (folder / "dmg.json.gz").write_bytes(b"\x1f\x8bquebrado")
    assert load_reading(folder, "dmg", "abc") is None
    good = tmp_path / "dmg.json.gz"
    good.write_bytes(gzip.compress(b'{"sha256": "abc", "paginas": {}}'))
    keep_reading(good, folder)
    assert load_reading(folder, "dmg", "abc") is not None
    assert (folder / "dmg.json.gz").read_bytes() == b"\x1f\x8bquebrado"
