"""Transforma os blocos do livro em uma árvore de seções."""

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from app.schemas.registros import Bloco, Quadro, Tabela, Texto
from ingestion.layout import Block, Box, Heading, Paragraph, Table


@dataclass(eq=False)
class Section:
    title: str
    level: int
    page: int
    page_end: int
    parent: "Section | None" = None
    children: list["Section"] = field(default_factory=list)
    blocks: list[Block] = field(default_factory=list)

    def walk(self) -> Iterator["Section"]:
        yield self
        for child in self.children:
            yield from child.walk()

    def all_blocks(self) -> Iterator[Block]:
        """Conteúdo da seção com os títulos internos no lugar."""
        yield from self.blocks
        for child in self.children:
            yield Heading(child.level, child.title, child.page, 0, 0)
            yield from child.all_blocks()

    def paragraphs(self) -> list[Paragraph]:
        return [block for block in self.blocks if isinstance(block, Paragraph)]

    def tables(self) -> list[Table]:
        return [block for block in self.all_blocks() if isinstance(block, Table)]

    def find(self, title: str) -> "Section":
        for section in self.walk():
            if section.title == title:
                return section
        raise LookupError(f"Seção não encontrada: {title}")


def build_tree(blocks: Iterable[Block]) -> Section:
    root = Section("", 0, 0, 0)
    current = root
    for block in blocks:
        if isinstance(block, Heading):
            parent = current
            while parent.level >= block.level:
                parent = parent.parent
            current = Section(block.text, block.level, block.page, block.page, parent)
            parent.children.append(current)
        elif isinstance(block, Table):
            # Uma tabela de página inteira cai no meio de outra seção.
            _owner(block, current).blocks.append(block)
        else:
            current.blocks.append(block)
            current.page_end = max(current.page_end, getattr(block, "page_end", 0) or block.page)
    for section in root.walk():
        if not section.page:
            section.page = section.page_end
    return root


def _owner(table: Table, current: Section) -> Section:
    """A seção aberta com o mesmo nome da tabela, ou a atual."""
    section: Section | None = current
    while section is not None and section.level:
        if table.title and _subject(section.title) == _subject(table.title):
            return section
        section = section.parent
    return current


def _subject(title: str) -> list[str]:
    ignored = {"de", "da", "do", "classe"}
    return [word for word in re.findall(r"\w+", title.lower()) if word not in ignored]


def export_blocks(blocks: Iterable[Block]) -> list[Bloco]:
    result: list[Bloco] = []
    for block in blocks:
        if isinstance(block, Heading):
            result.append(Texto(tipo="titulo", texto=block.text))
        elif isinstance(block, Paragraph):
            result.append(Texto(tipo=block.kind, texto=block.text))
        elif isinstance(block, Table):
            result.append(export_table(block))
        elif isinstance(block, Box):
            result.append(Quadro(titulo=block.title, blocos=export_blocks(block.blocks)))
    return result


def export_table(table: Table) -> Tabela:
    return Tabela(titulo=table.title, colunas=table.columns, linhas=table.rows)


def to_text(blocks: Iterable[Bloco]) -> str:
    """Versão em texto corrido, usada na busca e nas características."""
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, Texto):
            parts.append(("• " if block.tipo == "item" else "") + block.texto)
        elif isinstance(block, Tabela):
            rows = [block.colunas, *block.linhas]
            parts.append("\n".join([block.titulo, *(" | ".join(row) for row in rows)]).strip())
        else:
            parts.append(f"{block.titulo}\n\n{to_text(block.blocos)}")
    return "\n\n".join(part for part in parts if part)
