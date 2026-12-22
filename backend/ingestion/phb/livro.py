"""Importação do Livro do Jogador, do PDF aos registros."""

import re

from ingestion.conferencia import apply_decisions
from ingestion.estrutura import build_tree
from ingestion.fichas import read_stat_block
from ingestion.layout import Box, build_blocks, read_page
from ingestion.livro import Book, ImportedPage, Source
from ingestion.pdf import Page, PdfBook
from ingestion.phb.conferencias import DECISIONS
from ingestion.phb.estilo import (
    FIRST_PAGE,
    FOOTER_TOP,
    LAST_PAGE,
    PAGE_OFFSET,
    SKIPPED_PAGES,
    STYLE,
)
from ingestion.phb.registros import extract
from ingestion.phb.validacao import CROSS_CHECKED, validate
from ingestion.texto import Vocabulary

CODE = "phb"
TITLE = "Livro do Jogador"
PAGE_COUNT = 397


def recognizes(pdf: PdfBook) -> bool:
    if len(pdf) != PAGE_COUNT:
        return False
    text = " ".join(line.text for line in pdf.page(FIRST_PAGE).lines)
    return "Bem-vindo à Aventura" in text


def read_source(source: Source) -> Book:
    return read(list(source.pdf.pages()))


def read(pages: list[Page]) -> Book:
    body = [page for page in pages if FIRST_PAGE <= page.number <= LAST_PAGE]
    problems = _check_page_numbers(body)
    vocabulary = Vocabulary(line.text for page in body for line in page.lines)
    content = [
        (page, item)
        for page in body
        if page.number not in SKIPPED_PAGES
        for item in read_page(page, STYLE, vocabulary)
    ]
    root = build_tree(build_blocks(content, STYLE, vocabulary))

    by_number = {page.number: page for page in body}
    stat_blocks = [
        (section, read_stat_block(block, by_number[block.page], STYLE, vocabulary))
        for section in root.walk()
        for block in section.blocks
        if isinstance(block, Box) and block.kind == "ficha"
    ]
    records = extract(root, stat_blocks)
    problems += validate(root, records)
    problems += apply_decisions(records, DECISIONS)
    return Book(
        code=CODE,
        title=TITLE,
        edition="2024",
        translation="não oficial",
        page_offset=PAGE_OFFSET,
        root=root,
        records=records,
        pages=[
            ImportedPage(page.number, _printed(page.number), "texto nativo", _raw_text(page))
            for page in pages
        ],
        cross_checked=CROSS_CHECKED,
        problems=problems,
    )


def _printed(number: int) -> int | None:
    return number - PAGE_OFFSET if FIRST_PAGE - 6 <= number <= 390 else None


def _raw_text(page: Page) -> str:
    return "\n".join(line.text.strip() for line in page.lines)


def _check_page_numbers(pages: list[Page]) -> list[str]:
    """O número impresso no rodapé precisa bater com o deslocamento."""
    problems = []
    for page in pages:
        for line in page.lines:
            text = line.text.strip()
            if line.box.y0 > FOOTER_TOP and re.fullmatch(r"\d{1,3}", text):
                if int(text) != page.number - PAGE_OFFSET:
                    problems.append(f"página {page.number} do PDF: rodapé mostra {text}")
    return problems
