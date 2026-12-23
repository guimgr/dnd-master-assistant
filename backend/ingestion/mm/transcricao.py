"""Transcrição do Livro dos Monstros, que é só fotografia e não tem texto no PDF.

O texto foi lido das fotos por dois programas de OCR e conferido com as páginas. Ele fica em
data/livros/mm.json.gz, junto do PDF e fora do Git. Sem esse arquivo não há o que importar.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from app.schemas.registros import Atributo, ValorAtributo
from ingestion.fichas import ATTRIBUTES, StatBlock, assemble, signed
from ingestion.layout import Block, Box, Heading, Paragraph, Table
from ingestion.leitura import find_reading, readings

HEADING = re.compile(r"^(#{1,6}) (.+)$")
SCORE = re.compile(r"^(For|Des|Con|Int|Sab|Car) (\d+) ([+-]\d+) ([+-]\d+)$")
FIELD = re.compile(
    r"^(CA|Iniciativa|PV|Deslocamento|Perícias|Vulnerabilidades|Resistências|Imunidades"
    r"|Equipamento|Sentidos|Idiomas|ND) (.+)$"
)
# Os títulos de dentro da ficha ("Ações") não abrem seção no sumário.
STAT_BLOCK_HEADING = 6

Item = str | dict


@dataclass(frozen=True)
class Transcription:
    index: dict[str, int]  # Índice de blocos de estatísticas: nome e página impressa
    # Página do PDF e o que há nela. A ficha fica na seção do nome dela; quando o livro a imprime em
    # outra página, "pagina" diz qual.
    pages: dict[int, list[Item]]
    # A transcrição foi feita com este mesmo arquivo PDF.
    same_pdf: bool = True

    def read(self) -> tuple[list[Block], list[StatBlock]]:
        """Blocos do livro em ordem e, à parte, as fichas que estão entre eles."""
        blocks: list[Block] = []
        stat_blocks: list[StatBlock] = []
        for page, items in self.pages.items():
            for item in items:
                if isinstance(item, dict) and "ficha" in item:
                    own = item.get("pagina", page)
                    stat_blocks.append(read_stat_block(item["ficha"], item["linhas"], own))
                    blocks.append(stat_blocks[-1].box)
                else:
                    blocks.append(read_item(item, page))
        return blocks, stat_blocks

    def page_texts(self) -> dict[int, str]:
        texts: dict[int, list[str]] = {}
        for page, items in self.pages.items():
            for item in items:
                own = item.get("pagina", page) if isinstance(item, dict) else page
                texts.setdefault(own, []).append(to_text(item))
        return {page: "\n".join(lines) for page, lines in texts.items()}


def load_transcription(folder: Path, book: str, digest: str) -> Transcription | None:
    """De preferência a feita com este PDF. Outra cópia do livro também serve: o texto não depende
    de medidas do arquivo, só do número das páginas."""
    data = find_reading(folder, book, digest)
    if data is None:
        data = next((item for item in readings(folder, book) if "indice" in item), None)
    if data is None:
        return None
    pages = {int(number): items for number, items in data["paginas"].items()}
    return Transcription(data["indice"], pages, data["sha256"] == digest)


def read_item(item: Item, page: int) -> Block:
    if isinstance(item, str):
        heading = HEADING.match(item)
        if heading:
            return Heading(len(heading[1]), heading[2], page, 0, 0)
        kind = "item" if item.startswith("• ") else "paragrafo"
        return Paragraph(item.removeprefix("• "), page, kind, page)
    if "tabela" in item:
        return Table(item["tabela"], item["colunas"], item["linhas"], page)
    return Box("quadro", item["quadro"], page, [read_item(part, page) for part in item["blocos"]])


def read_stat_block(name: str, lines: list[str], page: int) -> StatBlock:
    """A ficha vem em linhas: descrição, atributos, campos, seções e habilidades."""
    description, *rest = lines
    scores: dict[Atributo, ValorAtributo] = {}
    fields: dict[str, str] = {}
    blocks: list[Block] = []
    for line in rest:
        score, field = SCORE.match(line), FIELD.match(line)
        if blocks or line.startswith("#"):
            block = read_item(line, page)
            if isinstance(block, Heading):
                block.level = STAT_BLOCK_HEADING
            blocks.append(block)
        elif score:
            scores[ATTRIBUTES[score[1]]] = ValorAtributo(
                valor=int(score[2]), modificador=signed(score[3]), salvaguarda=signed(score[4])
            )
        elif field:
            fields[field[1]] = field[2]
        else:
            raise ValueError(f"{name}, página do PDF {page}: linha inesperada: {line!r}")
    return assemble(Box("ficha", name, page), name, description, scores, fields, blocks)


def to_text(item: Item) -> str:
    """Texto simples da página, sem os sinais de título."""
    if isinstance(item, str):
        return item.lstrip("# ")
    if "tabela" in item:
        rows = [item["colunas"], *item["linhas"]]
        return "\n".join([item["tabela"], *(" | ".join(row) for row in rows)])
    if "ficha" in item:
        return "\n".join([item["ficha"], *map(to_text, item["linhas"])])
    return "\n".join([item["quadro"], *map(to_text, item["blocos"])])
