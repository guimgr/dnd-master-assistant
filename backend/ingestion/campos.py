"""Leitura dos campos e traços de uma seção, igual para todos os livros."""

import re

from pydantic import ValidationError

from app.schemas.registros import CONTENT_MODELS, Categoria, Traco
from ingestion.estrutura import Section, export_blocks, to_text
from ingestion.layout import Paragraph
from ingestion.registro import Record
from ingestion.texto import plain

FIELD = re.compile(r"\*\*(?P<label>[^*]+?):?\*\*:?\s*(?P<value>.*?)(?=\s\*\*[^*]+?:\*\*|$)", re.S)
TRAIT = re.compile(r"^\*{2,3}(?P<name>[^*]+?)[.:]?\*{2,3}[.:]?\s*(?P<text>.*)$", re.S)
COIN = {"PC": 1, "PP": 10, "PE": 50, "PO": 100, "PL": 1000}


def money(text: str | None) -> int | None:
    """Valor em peças de cobre."""
    match = re.search(r"([\d.]+)\+?(?: ou mais)? (P[CPEOL])\b", text or "")
    return int(match[1].replace(".", "")) * COIN[match[2]] if match else None


def fields_of(section: Section) -> dict[str, str]:
    """Campos no formato "**Rótulo:** valor", um ou mais por parágrafo."""
    fields: dict[str, str] = {}
    for paragraph in section.paragraphs():
        if paragraph.text.startswith("**") and not paragraph.text.startswith("***"):
            for match in FIELD.finditer(paragraph.text):
                fields.setdefault(match["label"].strip(), plain(match["value"]).strip())
    return fields


def traits_of(section: Section) -> list[Traco]:
    """Parágrafos que começam com um nome em negrito e itálico, com os que os seguem."""
    traits: list[Traco] = []
    for block in section.blocks:
        if not isinstance(block, Paragraph):
            continue
        match = TRAIT.match(block.text) if block.text.startswith("***") else None
        if match:
            traits.append(Traco(nome=match["name"], texto=match["text"]))
        elif traits:
            bullet = "• " if block.kind == "item" else ""
            traits[-1].texto += f"\n\n{bullet}{block.text}"
    return traits


def text_of(section: Section) -> str:
    return to_text(export_blocks(section.all_blocks()))


def make_record(
    book: str, category: Categoria, section: Section, name: str, data: dict, *, covers: bool = True
) -> Record:
    try:
        content = CONTENT_MODELS[category](**data)
    except ValidationError as error:
        raise ValueError(f"{category} {name!r}, página do PDF {section.page}: {error}") from error
    return Record(
        book, category, name, section.page, content, section,
        covers=list(section.walk()) if covers else [section],
        blocks=list(section.all_blocks()) if covers else list(section.blocks),
    )  # fmt: skip
