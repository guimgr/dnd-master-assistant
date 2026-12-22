"""Registro extraído de um livro, antes de ser gravado."""

import re
import unicodedata
from dataclasses import dataclass, field

from app.schemas.registros import Categoria, Modelo
from ingestion.estrutura import Section
from ingestion.layout import Block


@dataclass
class Record:
    book: str
    category: Categoria
    name: str
    page: int
    content: Modelo
    section: Section | None
    # Seções cujo texto já aparece no registro e não precisam de resultado próprio na busca.
    covers: list[Section] = field(default_factory=list)
    blocks: list[Block] = field(default_factory=list)
    nature: str = "regra"
    problems: list[tuple[str, str, str]] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.book}:{self.category}:{slug(self.name)}"


def slug(text: str) -> str:
    plain_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain_text).strip("-")
