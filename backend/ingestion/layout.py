"""Reconstrói a ordem de leitura e os blocos de cada página: texto, listas, tabelas e quadros."""

import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field, replace

from ingestion.pdf import Line, Page, Rect
from ingestion.texto import Run, Vocabulary, join, markdown, plain, runs

TABLE_COLORS = {"d3dee5", "e9edf4"}
SIDEBAR_COLOR = "dccdc6"
STAT_BLOCK_COLOR = "fbf9f7"
OCR_FIELD = "Ocr-Bold"

BULLET = re.compile(r"^\s*[•·●]\s*")
SENTENCE_END = re.compile(r"[.!?:;…”\"')\]]\s*$")


@dataclass
class Heading:
    level: int
    text: str
    page: int
    y: float
    size: float


@dataclass
class Paragraph:
    text: str
    page: int
    kind: str = "paragrafo"
    page_end: int = 0


@dataclass
class Table:
    title: str
    columns: list[str]
    rows: list[list[str]]
    page: int


@dataclass
class Box:
    """Quadro de destaque ou ficha de criatura."""

    kind: str
    title: str
    page: int
    blocks: list["Block"] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)


Block = Heading | Paragraph | Table | Box


@dataclass(frozen=True)
class Style:
    """Particularidades tipográficas de um livro."""

    heading_level: Callable[[Line], int | None]
    is_noise: Callable[[Line, Page], bool]
    split_at_heading: Callable[[Page, int], bool]
    # Distância até a próxima linha quando a frase ficou aberta.
    open_gap: float = 3.2


@dataclass
class _Item:
    box: Rect
    content: "Line | Table | Box"


def read_page(page: Page, style: Style, vocabulary: Vocabulary) -> list["Line | Table | Box"]:
    """Conteúdo da página em ordem de leitura."""
    lines = [line for line in page.lines if not style.is_noise(line, page)]
    lines = _restore_drop_caps(page, lines)
    items, lines = _tables(page, lines, vocabulary)
    boxes, lines, items = _boxes(page, lines, items, style, vocabulary)
    items += boxes
    items += [_Item(line.box, line) for line in lines]
    return [item.content for item in _reading_order(items, page, style)]


def _restore_drop_caps(page: Page, lines: list[Line]) -> list[Line]:
    """Devolve a letra capitular à primeira palavra e alinha as linhas que a contornam."""
    for capital in [line for line in lines if line.main.size > 30 and "Jenevers" in line.main.font]:
        lines = [line for line in lines if line is not capital]
        start = _column_start(page, capital.box.x0)
        beside = [
            line for line in lines
            if capital.box.y0 - 4 < line.box.center[1] < capital.box.y1
            and -6 < line.box.x0 - capital.main.box.x1 < 16
        ]  # fmt: skip
        letter = capital.text.strip()
        for line in sorted(beside, key=lambda line: line.box.y0):
            first = replace(line.spans[0], text=letter + line.spans[0].text)
            moved = Line((first, *line.spans[1:]), replace(line.box, x0=start))
            lines[lines.index(line)] = moved
            letter = ""
    return lines


def gutter(page: Page) -> float:
    return 319 if page.number % 2 else 293


def _column_start(page: Page, x: float) -> float:
    left = 74 if page.number % 2 else 48
    return left if x < gutter(page) else left + 255


# Tabelas


def _tables(
    page: Page, lines: list[Line], vocabulary: Vocabulary
) -> tuple[list[_Item], list[Line]]:
    cells = [part for fill in page.fills if fill.color in TABLE_COLORS for part in fill.parts]
    items = []
    for grid in _group_cells(cells):
        table_box, table, used = _read_table(page, grid, lines, vocabulary)
        lines = [line for line in lines if id(line) not in used]
        items.append(_Item(table_box, table))
    return items, lines


def _group_cells(cells: list[Rect]) -> list[list[Rect]]:
    """Separa as células em tabelas: linhas coladas umas nas outras, com a mesma largura."""
    rows: dict[tuple[float, float], list[Rect]] = {}
    for cell in sorted(cells, key=lambda cell: (cell.y0, cell.x0)):
        if cell.x1 - cell.x0 < 4 or cell.y1 - cell.y0 < 4:
            continue
        side = next(
            (
                key
                for key, row in rows.items()
                if abs(key[0] - cell.y0) < 1.5
                and min(abs(cell.x0 - other.x1) for other in row) < 1.5
            ),
            None,
        )
        rows.setdefault(side or (cell.y0, cell.x0), []).append(cell)
    groups: list[list[list[Rect]]] = []
    for row in sorted(rows.values(), key=lambda row: row[0].y0):
        for group in groups:
            above = group[-1]
            if (
                abs(max(cell.y1 for cell in above) - row[0].y0) < 2
                and abs(above[0].x0 - row[0].x0) < 2
                and abs(above[-1].x1 - row[-1].x1) < 2
            ):
                group.append(row)
                break
        else:
            groups.append([row])
    return [[cell for row in group for cell in row] for group in groups]


def _read_table(
    page: Page, grid: list[Rect], lines: list[Line], vocabulary: Vocabulary
) -> tuple[Rect, Table, set[int]]:
    x0, x1 = min(cell.x0 for cell in grid), max(cell.x1 for cell in grid)
    y0, y1 = min(cell.y0 for cell in grid), max(cell.y1 for cell in grid)
    starts: list[float] = []
    for cell in sorted(grid, key=lambda cell: cell.x0):
        if not starts or cell.x0 - starts[-1] > 3:
            starts.append(cell.x0)
    used: set[int] = set()

    headers: list[Line] = []
    title, top = [], y0
    above = [
        line for line in lines
        if line.box.y1 <= y0 + 3
        and y0 - line.box.y0 < 90
        and x0 - 3 <= line.box.center[0] <= x1 + 3
    ]  # fmt: skip
    for line in sorted(above, key=lambda line: -line.box.y0):
        font = line.main.font
        if top - line.box.y1 > 9:
            break
        # Alguns cabeçalhos foram impressos sem negrito.
        plain_header = font.startswith("ScalaSans-Regular") and y0 - line.box.y1 < 6
        if (font == "ScalaSans-BoldLF" or plain_header) and not title:
            headers.append(line)
        elif font == "ScalaSansCaps-Bold":
            title.insert(0, line.text.strip())
        else:
            break
        used.add(id(line))
        top = min(top, line.box.y0)

    lines = _split_across_cells(grid, [line for line in lines if id(line) not in used], used)
    rows: list[list[str]] = []
    row_starts: list[float] = []
    for cell in sorted(grid, key=lambda cell: (cell.y0, cell.x0)):
        if not row_starts or cell.y0 - row_starts[-1] > 1.5:
            row_starts.append(cell.y0)
            rows.append([""] * len(starts))
        column = min(range(len(starts)), key=lambda index: abs(starts[index] - cell.x0))
        inside = [
            line for line in lines
            if id(line) not in used and cell.contains(line.box.center, 0.5)
        ]  # fmt: skip
        used.update(id(line) for line in inside)
        rows[-1][column] = _cell_text(inside, vocabulary)

    columns = _column_names(headers, [*starts, x1], vocabulary)
    table = Table(" ".join(title), columns, rows, page.number)
    return Rect(x0, top, x1, y1), table, used


def _split_across_cells(grid: list[Rect], lines: list[Line], used: set[int]) -> list[Line]:
    """Uma linha gravada como um só texto pode ocupar duas células."""
    result = []
    for line in lines:
        y = line.box.center[1]
        cell = next((cell for cell in grid if cell.contains((line.box.x0 + 1, y))), None)
        if (
            cell is None
            or line.box.x1 < cell.x1 + 6
            or not any(
                other.contains((line.box.x1 - 1, y)) and other.x0 > cell.x0 for other in grid
            )
        ):
            result.append(line)
            continue
        used.add(id(line))
        pieces = [span for span in line.spans if span.text.strip()]
        if len(pieces) > 1:
            result += [Line((span,), span.box) for span in pieces]
        else:
            result += _split_at(line, cell.x1)
    return result


def _column_names(headers: list[Line], edges: list[float], vocabulary: Vocabulary) -> list[str]:
    def column_of(box: Rect) -> int:
        return max((i for i, edge in enumerate(edges[:-1]) if box.center[0] >= edge - 2), default=0)

    names: dict[int, list[Line]] = {}
    groups: list[Line] = []
    for line in headers:
        first, last = column_of(replace(line.box, x1=line.box.x0)), column_of(line.box)
        crosses = line.box.x1 > edges[last + 1] + 4 or first != last
        pieces = [span for span in line.spans if span.text.strip()]
        if crosses and len(pieces) > 1:
            for span in pieces:
                names.setdefault(column_of(span.box), []).append(Line((span,), span.box))
        elif crosses and any(line.box.y1 < other.box.y0 + 3 for other in headers):
            groups.append(line)
        elif crosses and first != last and len(pieces) == 1:
            for piece in _split_at(line, edges[last]):
                names.setdefault(column_of(piece.box), []).append(piece)
        else:
            names.setdefault(column_of(line.box), []).append(line)
    result = [
        plain(_cell_text(names.get(index, []), vocabulary)) for index in range(len(edges) - 1)
    ]
    for group in groups:
        for index, name in enumerate(result):
            center = (edges[index] + edges[index + 1]) / 2
            if name and (name.isdigit() or group.box.x0 - 15 <= center <= group.box.x1 + 15):
                result[index] = f"{group.text.strip()}: {name}"
    return result


def _split_at(line: Line, edge: float) -> list[Line]:
    """Separa dois cabeçalhos gravados como um só texto, no espaço mais próximo da coluna."""
    text, box = line.text.strip(), line.box
    width = (box.x1 - box.x0) / len(text)
    spaces = [index for index, char in enumerate(text) if char == " "]
    if not spaces:
        return [line]
    cut = min(spaces, key=lambda index: abs(box.x0 + index * width - edge))
    middle = box.x0 + cut * width
    return [
        Line((replace(line.main, text=part),), replace(box, x0=x0, x1=x1))
        for part, x0, x1 in (
            (text[:cut], box.x0, middle),
            (text[cut + 1 :], middle + width, box.x1),
        )
    ]


def _cell_text(lines: list[Line], vocabulary: Vocabulary) -> str:
    result: list[Run] = []
    for line in _rows_of(lines):
        result = join(result, line, vocabulary)
    return markdown(result)


def _rows_of(lines: list[Line]) -> Iterator[list[Run]]:
    """Fragmentos na mesma altura formam uma só linha."""
    current: list[Line] = []
    for line in sorted(lines, key=lambda line: (line.box.y0, line.box.x0)):
        if current and abs(line.box.y0 - current[0].box.y0) > 3:
            yield _merge(current)
            current = []
        current.append(line)
    if current:
        yield _merge(current)


def _merge(lines: list[Line]) -> list[Run]:
    result: list[Run] = []
    for line in sorted(lines, key=lambda line: line.box.x0):
        result += ([(" ", "")] if result else []) + runs(line)
    return result


# Quadros e fichas


def _boxes(
    page: Page, lines: list[Line], items: list[_Item], style: Style, vocabulary: Vocabulary
) -> tuple[list[_Item], list[Line], list[_Item]]:
    boxes = []
    for fill in page.fills:
        if fill.color not in (SIDEBAR_COLOR, STAT_BLOCK_COLOR) or fill.box.y1 - fill.box.y0 < 25:
            continue
        inside = [line for line in lines if fill.box.contains(line.box.center, 1)]
        if not inside:
            continue
        lines = [line for line in lines if not fill.box.contains(line.box.center, 1)]
        nested = [item for item in items if fill.box.contains(item.box.center)]
        items = [item for item in items if not fill.box.contains(item.box.center)]
        if fill.color == STAT_BLOCK_COLOR:
            boxes.append(_Item(fill.box, Box("ficha", "", page.number, lines=inside)))
            continue
        content = sorted(
            [*nested, *(_Item(line.box, line) for line in inside)],
            key=lambda item: (item.box.y0, item.box.x0),
        )
        title = []
        while content and _is_box_title(content[0].content):
            title.append(content.pop(0).content.text.strip())
        base = min(line.box.x0 for line in inside)
        contents = [(page, item.content) for item in content]
        blocks = build_blocks(contents, style, vocabulary, lambda _page, _x, base=base: base)
        boxes.append(_Item(fill.box, Box("quadro", " ".join(title), page.number, blocks)))
    return boxes, lines, items


def _is_box_title(content: object) -> bool:
    return isinstance(content, Line) and content.main.font == "ScalaSansCaps-Bold"


# Ordem de leitura


def _reading_order(items: list[_Item], page: Page, style: Style) -> list[_Item]:
    middle = gutter(page)
    wide = [item for item in items if item.box.x0 < middle - 12 and item.box.x1 > middle + 12]
    cuts = {id(item): item for item in wide}
    for item in items:
        if isinstance(item.content, Line):
            level = style.heading_level(item.content)
            if level is not None and style.split_at_heading(page, level):
                cuts[id(item)] = item
    ordered: list[_Item] = []
    rest = [item for item in items if id(item) not in cuts]
    for cut in sorted(cuts.values(), key=lambda item: item.box.y0):
        above = [item for item in rest if item.box.center[1] < cut.box.y0]
        ordered += _columns(above, middle)
        ordered.append(cut)
        taken = {id(item) for item in above}
        rest = [item for item in rest if id(item) not in taken]
    return ordered + _columns(rest, middle)


def _columns(items: list[_Item], middle: float) -> list[_Item]:
    left = [item for item in items if item.box.center[0] < middle]
    right = [item for item in items if item.box.center[0] >= middle]
    return [*_top_down(left), *_top_down(right)]


def _top_down(items: list[_Item]) -> list[_Item]:
    ordered = sorted(items, key=lambda item: item.box.y0)
    # Fragmentos da mesma linha podem variar um pouco na altura.
    result: list[_Item] = []
    row: list[_Item] = []
    for item in ordered:
        if row and item.box.y0 - row[0].box.y0 > 3:
            result += sorted(row, key=lambda item: item.box.x0)
            row = []
        row.append(item)
    return result + sorted(row, key=lambda item: item.box.x0)


# Parágrafos


ColumnStart = Callable[[Page, float], float]


class _Builder:
    def __init__(self, style: Style, vocabulary: Vocabulary, column_start: ColumnStart) -> None:
        self.style = style
        self.column_start = column_start
        self.hanging = False
        self.vocabulary = vocabulary
        self.blocks: list[Block] = []
        self.runs: list[Run] = []
        self.kind = "paragrafo"
        self.first_page = 0
        self.first: Line | None = None
        self.last: Line | None = None
        self.last_page = 0

    def flush(self) -> None:
        text = markdown(self.runs)
        if text:
            self.blocks.append(Paragraph(text, self.first_page, self.kind, self.last_page))
        self.runs, self.first, self.last, self.hanging = [], None, None, False

    def heading(self, line: Line, level: int, page: int) -> None:
        pending = bool(self.runs)
        self.flush()
        previous = self.blocks[-1] if self.blocks and not pending else None
        text = line.text.strip()
        if (
            isinstance(previous, Heading)
            and previous.level == level
            and previous.page == page
            and abs(previous.size - line.main.size) < 0.2
            and -3 <= line.box.y0 - previous.y < previous.size * 1.7
        ):
            previous.text = plain(
                markdown(join([(previous.text, "")], [(text, "")], self.vocabulary))
            )
            previous.y = line.box.y0
            return
        self.blocks.append(
            Heading(level, re.sub(r"\s+", " ", text), page, line.box.y0, line.main.size)
        )

    def block(self, block: Block) -> None:
        if isinstance(block, Table) and not block.title and self._extends_table(block):
            return
        # Uma tabela no meio da página não encerra a frase que continua depois dela.
        if self.runs and SENTENCE_END.search(_text(self.runs)):
            self.flush()
        if self.runs:
            self.blocks.append(block)
            self.last = None
            return
        self.blocks.append(block)

    def _extends_table(self, table: Table) -> bool:
        """Tabela sem título e com as mesmas colunas continua a anterior."""
        previous = self.blocks[-1] if self.blocks else None
        if not isinstance(previous, Table) or previous.columns != table.columns:
            return False
        previous.rows += table.rows
        return True

    def line(self, line: Line, page: Page) -> None:
        bullet = BULLET.match(line.text)
        if self.runs and not self._continues(line, page, bool(bullet)):
            self.flush()
        content = runs(line)
        if not self.runs:
            self.kind = "item" if bullet else "paragrafo"
            self.first_page, self.first = page.number, line
            if bullet:
                content = _without_bullet(content)
            self.runs = content
        elif (
            self.last and self.last_page == page.number and abs(line.box.y0 - self.last.box.y0) <= 3
        ):
            self.runs = [*self.runs, (" ", ""), *content]
        else:
            self.runs = join(self.runs, content, self.vocabulary)
        self.last, self.last_page = line, page.number

    def _continues(self, line: Line, page: Page, bullet: bool) -> bool:
        if bullet:
            return False
        finished = bool(SENTENCE_END.search(_text(self.runs)))
        if self.last is None or self.first is None:
            return not finished
        same_page = page.number == self.last_page
        if same_page and abs(line.box.y0 - self.last.box.y0) <= 3:
            return True
        if _family(line) != _family(self.last):
            return False
        indent = line.box.x0 - self.column_start(page, line.box.x0)
        if _opens_field(line) or (finished and _is_bold(line) and indent < 3):
            return False
        if self.first.spans[0].font == OCR_FIELD and same_page:
            return line.box.x0 - self.first.box.x0 > 3
        if not same_page or line.box.y0 < self.last.box.y0:
            # Nova coluna ou página: continua se a frase ficou aberta ou se há recuo de lista.
            return not finished or (self.kind == "item" and indent > 5)
        if line.box.y0 - self.last.box.y1 > (3.2 if finished else self.style.open_gap):
            return False
        if self.kind == "item":
            return line.box.x0 - self.first.box.x0 > 3
        # A referência é a linha anterior, porque o texto às vezes contorna uma ilustração.
        step = line.box.x0 - self.last.box.x0
        if self.last is self.first and 5 < step < 12 and _is_bold(self.first):
            self.hanging = True
            return True
        if self.hanging:
            return line.box.x0 - self.first.box.x0 > 3
        indented = 5 < step < 12 or (abs(step) < 1 and 5 < indent < 12)
        return not (finished and indented)


def _opens_field(line: Line) -> bool:
    """Campos como "Alcance:" começam sempre em linha própria."""
    if line.spans[0].font == OCR_FIELD:
        return True
    return line.main.font == "ScalaSans-BoldLF" and line.main.text.rstrip()[-1:] in (":", ".")


def _family(line: Line) -> str:
    font = line.main.font
    return "Scala" if font.startswith("Scala") else font.split("-")[0][:4]


def _is_bold(line: Line) -> bool:
    return "Bold" in line.main.font


def _text(items: list[Run]) -> str:
    return "".join(text for text, _ in items)


def _without_bullet(items: list[Run]) -> list[Run]:
    result = list(items)
    while result and not BULLET.sub("", result[0][0]).strip():
        result.pop(0)
    if result:
        result[0] = (BULLET.sub("", result[0][0]), result[0][1])
    return result


def build_blocks(
    content: Iterable[tuple[Page, "Line | Table | Box"]],
    style: Style,
    vocabulary: Vocabulary,
    column_start: ColumnStart = _column_start,
) -> list[Block]:
    builder = _Builder(style, vocabulary, column_start)
    for page, item in content:
        if not isinstance(item, Line):
            builder.block(item)
            continue
        level = style.heading_level(item)
        if level is None:
            builder.line(item, page)
        else:
            builder.heading(item, level, page.number)
    builder.flush()
    return builder.blocks
