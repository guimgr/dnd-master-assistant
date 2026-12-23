"""Importação do Livro do Mestre, do PDF digitalizado aos registros."""

import re
from dataclasses import replace
from pathlib import Path

from ingestion.colunas import (
    COLUMN_SLACK,
    COLUMN_WIDTH,
    Placed,
    finish_tables,
    left_margin,
    read_columns,
)
from ingestion.digitalizado import HEADINGS, SIZES, interpret_book, restyled
from ingestion.dmg.estilo import (
    CHAPTER_BOTTOM,
    CHAPTERS,
    FIRST_PAGE,
    LAST_PAGE,
    MAPS,
    PAGE_OFFSET,
    SKIPPED_PAGES,
    STYLE,
    THREE_COLUMNS,
    WIDE_TABLES,
)
from ingestion.dmg.registros import extract
from ingestion.dmg.validacao import CROSS_CHECKED, validate
from ingestion.estrutura import Section, build_tree
from ingestion.layout import SENTENCE_END, Block, Box, Heading, Paragraph, Table, build_blocks
from ingestion.leitura import Reading, load_reading, reading_files
from ingestion.livro import Book, ImportedPage, Source
from ingestion.numeros import fix_dice
from ingestion.pdf import Line, Page, PdfBook, Rect, Span
from ingestion.texto import Vocabulary, join, plain
from ingestion.titulos import title_case

CODE = "dmg"
TITLE = "Livro do Mestre"
PAGE_COUNT = 385

# "Item maravilhoso, raro (requer sintonização)", "Veneno de contato" e outras classificações.
KIND = re.compile(
    r"^((Anel|Arma|Armadura|Bastão|Cajado|Cetro|Item maravilhoso|Pergaminho|Poção|Varinha)\b"
    r".*,(?: |$)"
    r"|Veneno de |Presente sobrenatural|Contágio |Armadilha |Perigo |Objeto |Instalação de )"
)
KIND_OPEN = re.compile(r"(,| ou| muito| armadilha| perigo| incômodo)$")
OPEN_SENTENCE = re.compile(r"(-| (a|as|o|os|e|de|da|do|das|dos|em|um|uma|que|para|com|por|ou))$")
KIND_FONT = "Tipo-Ital"

Item = Line | Table | Box


def recognizes(pdf: PdfBook) -> bool:
    if len(pdf) != PAGE_COUNT:
        return False
    text = " ".join(line.text for line in pdf.page(8).lines)
    return "escudo do DM" in text


def read_source(source: Source) -> Book:
    """Sem o arquivo de leitura conferida o livro também entra, mas com mais erros do OCR."""
    reading = load_reading(source.readings_dir, CODE, source.sha256)
    book = read(interpret_book(source.path, len(source.pdf)), reading)
    if reading is None:
        book.action = _missing_reading(source.readings_dir)
    return book


def _missing_reading(folder: Path) -> str:
    name = f"{CODE}.json.gz"
    found = ", ".join(path.name for path in reading_files(folder, CODE))
    reason = (
        f"o arquivo de correções ({found}) está danificado ou foi feito para outro PDF."
        if found
        else f"falta o arquivo de correções {name}."
    )
    return (
        f"{reason} O livro entrou só com a leitura automática: faltam registros, e há tabelas e "
        f"números errados. Arraste {name} para cima de importar_livros.bat para corrigir."
    )


def read(pages: list[Page], reading: Reading | None = None) -> Book:
    checked = reading is not None
    reading = reading or Reading()
    root = build_tree(read_blocks(pages, reading))
    _add_maps(root)
    records, problems = extract(root, reading.creatures, checked=checked)
    problems += validate(root, records)
    return Book(
        code=CODE,
        title=TITLE,
        edition="2024",
        translation="oficial",
        page_offset=PAGE_OFFSET,
        root=root,
        records=records,
        pages=[
            ImportedPage(
                page.number,
                page.number - PAGE_OFFSET if page.number > PAGE_OFFSET else None,
                "texto digitalizado" + (" e conferido" if checked else ""),
                "\n".join(line.text.strip() for line in page.lines),
            )
            for page in pages
        ],
        cross_checked=CROSS_CHECKED,
        problems=problems,
    )


def read_blocks(pages: list[Page], reading: Reading) -> list[Block]:
    body = [
        _with_chapter(reading.correct(page))
        for page in pages
        if FIRST_PAGE <= page.number <= LAST_PAGE and page.number not in SKIPPED_PAGES
    ]
    vocabulary = Vocabulary(line.text for page in body for line in page.lines)
    margins = {page.number: left_margin(page) for page in body}

    def column_start(page: Page, x: float) -> float:
        margin = margins[page.number]
        return margin if x < margin + COLUMN_WIDTH - COLUMN_SLACK else margin + COLUMN_WIDTH

    def arrange(page: Page, lines: list[Line], placed: list[Placed]) -> list[Item]:
        wide = WIDE_TABLES.get(page.number, [])
        return read_columns(page, lines, vocabulary, wide, page.number in THREE_COLUMNS, placed)

    def sidebar(page: Page, area: Rect, lines: list[Line], placed: list[Placed]) -> Box:
        items = arrange(page, lines, placed)
        titles = []
        while items and isinstance(items[0], Line) and STYLE.heading_level(items[0]):
            titles.append(items.pop(0).text)
        content = finish_tables((page, item) for item in items)
        start = min((line.box.x0 for line in lines), default=area.x0)
        blocks = build_blocks(content, STYLE, vocabulary, lambda _page, _x: start)
        blocks = _finish(blocks, vocabulary)
        return Box("quadro", title_case(" ".join(titles)), page.number, blocks)

    content: list[tuple[Page, Item]] = []
    for page in body:
        lines = _mark_kinds([line for line in page.lines if not STYLE.is_noise(line, page)])
        placed: list[Placed] = reading.placed(page.number)
        for area in [fill.box for fill in page.fills]:
            inside = [line for line in lines if area.contains(line.box.center)]
            nested = [item for item in placed if area.contains(item[0].center)]
            lines = [line for line in lines if line not in inside]
            placed = [item for item in placed if item not in nested]
            placed.append((area, sidebar(page, area, inside, nested)))
        content += [(page, item) for item in arrange(page, lines, placed)]
    blocks = build_blocks(finish_tables(content), STYLE, vocabulary, column_start)
    return _finish(blocks, vocabulary)


def _mark_kinds(lines: list[Line]) -> list[Line]:
    """Dá fonte própria à linha em itálico abaixo do nome: "Item maravilhoso, raro"."""
    result = list(lines)
    for index, line in enumerate(lines):
        if not KIND.match(line.text) or not _below_heading(line, lines):
            continue
        result[index] = restyled(line, KIND_FONT)
        text, box = line.text, line.box
        while True:
            following = next(
                (i for i, other in enumerate(lines)
                 if 5 < other.box.y1 - box.y1 < 14 and abs(other.box.x0 - box.x0) < 12), None
            )  # fmt: skip
            if following is None or not _kind_continues(text, lines[following].text):
                break
            result[following] = restyled(lines[following], KIND_FONT)
            text, box = text + " " + lines[following].text, lines[following].box
    return result


def _kind_continues(text: str, following: str) -> bool:
    is_open = text.count("(") > text.count(")") or KIND_OPEN.search(text.rstrip())
    return bool(is_open) or following.startswith(("(+", "(requer", "(bronze"))


def _below_heading(line: Line, lines: list[Line]) -> bool:
    return any(
        STYLE.heading_level(other) in (3, 4)
        and 5 < line.box.y1 - other.box.y1 < 24
        and abs(line.box.x0 - other.box.x0) < 12
        for other in lines
    )


def _finish(blocks: list[Block], vocabulary: Vocabulary) -> list[Block]:
    result: list[Block] = []
    for block in blocks:
        if isinstance(block, Heading):
            block.text = title_case(block.text)
        elif isinstance(block, Table) and block.title.isupper():
            block.title = title_case(block.title)
        elif isinstance(block, Paragraph):
            block.text = fix_dice(block.text)
            previous = _open_paragraph(result, block)
            if previous is not None:
                runs = join([(previous.text, "")], [(block.text, "")], vocabulary)
                previous.text = "".join(text for text, _ in runs)
                previous.page_end = block.page_end
                continue
        result.append(block)
    return result


def _open_paragraph(blocks: list[Block], following: Paragraph) -> Paragraph | None:
    """Parágrafo anterior cuja frase continua neste, mesmo com tabela ou quadro no meio."""
    if following.kind == "item":
        return None
    for block in reversed(blocks):
        if isinstance(block, Heading):
            return None
        if isinstance(block, Paragraph):
            goes_on = _continues_sentence(block.text, following.text)
            return block if goes_on and not KIND.match(plain(block.text)) else None
    return None


def _continues_sentence(text: str, following: str) -> bool:
    if following[0].islower() or OPEN_SENTENCE.search(text):
        return True
    return following[0].isdigit() and not SENTENCE_END.search(text)


def _with_chapter(page: Page) -> Page:
    title = CHAPTERS.get(page.number)
    if title is None:
        return page
    lines = [line for line in page.lines if line.box.y1 > CHAPTER_BOTTOM]
    box = Rect(60, 50, 560, 80)
    span = Span(title, HEADINGS[1], SIZES[HEADINGS[1]], 0, box)
    return replace(page, lines=(Line((span,), box), *lines))


def _add_maps(root: Section) -> None:
    """Os mapas são só imagem: a seção leva à página, onde o aplicativo mostra a figura."""
    first = min(MAPS)
    appendix = Section(CHAPTERS[first], 1, first, max(MAPS), root)
    appendix.children = [
        Section(title, 2, number, number, appendix) for number, title in MAPS.items()
    ]
    root.children.append(appendix)
