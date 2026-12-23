"""Leitura conferida: correções do texto digitalizado, feitas olhando as páginas.

O arquivo fica em data/livros, junto do PDF e fora do Git, porque contém texto do livro. Ele vale
só para o PDF cuja soma SHA-256 está escrita nele. A importação funciona sem ele, com mais erros.
"""

import gzip
import hashlib
import json
import zlib
from dataclasses import dataclass, field, replace
from pathlib import Path

from ingestion.digitalizado import (
    BODY,
    FIELD,
    HEADINGS,
    LEAD,
    LINE_HEIGHT,
    TABLE_TITLE,
    mark_openings,
    restyled,
    split_opening,
)
from ingestion.layout import Block, Box, Heading, Paragraph, Table
from ingestion.pdf import Line, Page, Rect, Span

# Níveis escritos no arquivo: 0 é texto comum e 6, texto que abre com destaque.
ROLES = {0: BODY, 5: TABLE_TITLE, **HEADINGS}
OPENING_LEVEL = 6
GZIP = b"\x1f\x8b"


@dataclass(frozen=True)
class Creature:
    """Ficha transcrita da imagem, porque o OCR troca os números dela."""

    name: str
    page: int
    content: dict


@dataclass(frozen=True)
class Reading:
    lines: dict[int, dict[str, str]] = field(default_factory=dict)
    levels: dict[int, dict[str, int]] = field(default_factory=dict)  # Texto corrigido: nível
    added: dict[int, list[Line]] = field(default_factory=dict)  # Trechos que o OCR pulou
    erased: dict[int, list[Rect]] = field(default_factory=dict)  # Rótulos de ilustrações
    tables: dict[int, list[tuple[Rect, Table]]] = field(default_factory=dict)
    boxes: dict[int, list[tuple[Rect, Box]]] = field(default_factory=dict)
    creatures: list[Creature] = field(default_factory=list)

    def placed(self, page: int) -> list[tuple[Rect, Table | Box]]:
        return [*self.tables.get(page, []), *self.boxes.get(page, [])]

    def correct(self, page: Page) -> Page:
        """Troca as linhas lidas errado e tira as que já estão nas tabelas conferidas."""
        changes = self.lines.get(page.number, {})
        areas = [area for area, _ in self.placed(page.number)]
        areas += self.erased.get(page.number, [])
        lines = []
        for line in page.lines:
            x, y = line.box.center
            if any(a.x0 <= x <= a.x1 and a.y0 <= y <= a.y1 for a in areas):
                continue
            text = changes.get(line.text.strip())
            if text == "":
                continue
            if text is not None:
                line = _with_text(line, text)
            level = self.levels.get(page.number, {}).get(line.text.strip())
            if level == OPENING_LEVEL:
                line = split_opening(line, line.text.index(".") + 1)
            elif level is not None:
                line = restyled(line, ROLES[level])
            lines.append(line)
        lines += self.added.get(page.number, [])
        lines.sort(key=lambda line: (round(line.box.y1), line.box.x0))
        return replace(page, lines=tuple(mark_openings(lines)))


def _with_text(line: Line, text: str) -> Line:
    main = line.main
    font = BODY if main.font in (LEAD, FIELD) else main.font
    return replace(line, spans=(replace(main, text=text, font=font, box=line.box),))


def _added_line(x0: float, y0: float, x1: float, text: str, level: int = 0) -> Line:
    box = Rect(x0, y0, x1, y0 + LINE_HEIGHT)
    return restyled(Line((Span(text, BODY, LINE_HEIGHT, 0, box),), box), ROLES[level])


def _box(item: dict, page: int) -> Box:
    return Box("quadro", item["titulo"], page, [_block(block, page) for block in item["blocos"]])


def _block(block: str | dict, page: int) -> Block:
    if isinstance(block, dict):
        return Table(block["titulo"], block["colunas"], block["linhas"], page)
    if block.startswith("# "):
        return Heading(5, block.removeprefix("# "), page, 0, 0)
    kind = "item" if block.startswith("• ") else "paragrafo"
    return Paragraph(block.removeprefix("• "), page, kind, page)


def load_reading(folder: Path, book: str, digest: str) -> Reading | None:
    """A leitura feita para este PDF, mesmo que o arquivo tenha sido renomeado ao baixar."""
    data = find_reading(folder, book, digest)
    return _parse(data) if data else None


def find_reading(folder: Path, book: str, digest: str) -> dict | None:
    return next((r for r in readings(folder, book) if r.get("sha256") == digest), None)


def readings(folder: Path, book: str) -> list[dict]:
    return [data for path in reading_files(folder, book) if (data := _open(path))]


def keep_reading(path: Path, folder: Path) -> None:
    """Guarda na pasta dos livros um arquivo de correções entregue à parte, sem apagar outro."""
    content = path.read_bytes()
    if content in (other.read_bytes() for other in reading_files(folder, "")):
        return
    folder.mkdir(parents=True, exist_ok=True)
    name = path.name
    if (folder / name).exists():
        name = f"{name.split('.')[0]}-{hashlib.sha256(content).hexdigest()[:8]}.json.gz"
    (folder / name).write_bytes(content)


def is_reading(path: Path) -> bool:
    return ".json" in path.name.lower()


def reading_files(folder: Path, book: str) -> list[Path]:
    """`dmg.json.gz`, `dmg.json (1).gz` ou `dmg.json`, já descompactado pelo navegador."""
    if not folder.is_dir():
        return []
    return sorted(
        path
        for path in folder.iterdir()
        if path.name.lower().startswith(book) and is_reading(path) and path.is_file()
    )


def _open(path: Path) -> dict | None:
    try:
        content = path.read_bytes()
        if content.startswith(GZIP):
            content = gzip.decompress(content)
        data = json.loads(content)
    except (OSError, EOFError, ValueError, zlib.error):
        return None
    return data if isinstance(data, dict) else None


def _parse(data: dict) -> Reading:
    reading = Reading()
    for number, content in data["paginas"].items():
        page = int(number)
        reading.lines[page] = content.get("linhas", {})
        reading.levels[page] = content.get("niveis", {})
        reading.added[page] = [_added_line(*item) for item in content.get("acrescentar", [])]
        reading.erased[page] = [Rect(*area) for area in content.get("apagar", [])]
        reading.tables[page] = [
            (
                Rect(*item["area"]),
                Table(item["titulo"], item["colunas"], item["linhas"], page),
            )
            for item in content.get("tabelas", [])
        ]
        for item in content.get("quadros", []):
            box = (Rect(*item["area"]), _box(item, page))
            reading.boxes.setdefault(page, []).append(box)
            if "criatura" in item:
                reading.creatures.append(Creature(item["titulo"], page, item["criatura"]))
    return reading
