"""Ordem de leitura e tabelas de páginas digitalizadas, só pela posição das linhas.

Nas páginas digitalizadas não há áreas pintadas. Uma tabela é reconhecida porque o OCR
separa cada célula em uma linha própria: duas ou mais lado a lado na mesma coluna de texto.
"""

import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace

from ingestion.digitalizado import BODY, LEAD, TABLE_TITLE
from ingestion.layout import Box, Table
from ingestion.numeros import die_of, fix_dice, repair_rolls
from ingestion.pdf import Line, Page, Rect, Span
from ingestion.texto import Run, Vocabulary, join, markdown, runs

ROW_STEP = 12.7  # Distância mínima entre bases para começar uma linha nova da tabela
SAME_LINE = 4.5
MAX_GAP = 30
COLUMN_WIDTH = 250
COLUMN_SLACK = 16  # A margem varia um pouco com a página torta e com os quadros
ROLL = re.compile(r"^\s*(\d{1,2}|\d\d\s*[-–=]\s*\d\d)\s*$")
ROLL_ROW = re.compile(r"^\s*(\d\d\s*[-–=]\s*\d\d|\d{1,2})\s+(?:[|—]\s*)?([A-ZÀ-Ú“].*)$")
ROLL_HEADER = re.compile(r"^\s*([1TIl]?d[\dOoZzil]{1,3})\s+([A-ZÀ-Ú].*)$")
PLACED = "Pronto"
Placed = tuple[Rect, Table | Box]


@dataclass
class Column:
    left: float
    right: float
    items: list[Line | Table] = field(default_factory=list)


def left_margin(page: Page) -> float:
    """Margem da primeira coluna. A segunda começa sempre 250 pontos depois."""
    votes: Counter[int] = Counter()
    for line in page.lines:
        if line.main.font in (BODY, LEAD):
            for start in (0, COLUMN_WIDTH):
                if 44 <= line.box.x0 - start <= 76:
                    votes[round(line.box.x0 - start)] += 1
    if not votes:
        return 60
    return max(votes, key=lambda x: votes[x] + votes[x - 1] + votes[x + 1])


def read_columns(
    page: Page,
    lines: list[Line],
    vocabulary: Vocabulary,
    wide_tables: list[tuple[float, float]],
    three: bool,
    placed: Sequence[Placed] = (),
) -> list[Line | Table | Box]:
    """Conteúdo da página em ordem de leitura, com as tabelas montadas.

    Em placed vêm as tabelas conferidas e os quadros, que já estão prontos.
    """
    margin = left_margin(page)
    readable = [line for line in lines if re.search(r"\w|—", line.text)]
    readable = _split_rolls(readable) + [_mark(item, i) for i, item in enumerate(placed)]
    lines = sorted(readable, key=lambda line: (line.box.y1, line.box.x0))
    step, slack = (168, 9) if three else (COLUMN_WIDTH, COLUMN_SLACK)
    starts = [margin + step * index for index in range(3 if three else 2)]

    bands: list[list[Line]] = [[]]
    wide: list[list[Line]] = []
    edges = sorted(wide_tables)
    for top, bottom in edges:
        wide.append([line for line in lines if top <= line.box.y1 <= bottom])
        bands.append([])
    for line in lines:
        if any(top <= line.box.y1 <= bottom for top, bottom in edges):
            continue
        bands[sum(line.box.y1 > bottom for _, bottom in edges)].append(line)

    result: list[Line | Table] = []
    for index, band in enumerate(bands):
        for number, start in enumerate(starts):
            limit = starts[number + 1] - slack if number + 1 < len(starts) else page.width + 50
            begin = start - slack if number else -50
            column = [line for line in band if begin <= line.box.x0 < limit]
            result += _with_tables(column, page.number, vocabulary)
        if index < len(wide):
            result += _with_tables(wide[index], page.number, vocabulary)
    ready = [
        placed[int(item.text)][1] if isinstance(item, Line) and item.main.font == PLACED
        else item
        for item in result
    ]  # fmt: skip
    return ready


def _mark(item: Placed, index: int) -> Line:
    """Guarda o lugar de um bloco pronto na ordem de leitura."""
    area = item[0]
    box = Rect(area.x0, area.y0, area.x0 + 1, area.y0 + 9)
    return Line((Span(str(index), PLACED, 9, 0, box),), box)


def _split_rolls(lines: list[Line]) -> list[Line]:
    """O OCR às vezes lê o resultado do dado e o texto ao lado como uma linha só."""
    result = []
    for line in lines:
        match = ROLL_HEADER.match(line.text) or (
            ROLL_ROW.match(line.text) if _near_rolls(line, lines) else None
        )
        if not match or len(line.spans) > 1:
            result.append(line)
            continue
        box = line.box
        cut = box.x0 + (box.x1 - box.x0) * match.start(2) / len(line.text)
        cut = max(cut, box.x0 + 15)
        for text, x0, x1 in ((match[1], box.x0, cut - 6), (match[2], cut, box.x1)):
            part = Rect(x0, box.y0, x1, box.y1)
            result.append(replace(line, spans=(replace(line.main, text=text, box=part),), box=part))
    return result


def _near_rolls(line: Line, lines: list[Line]) -> bool:
    """Há outros resultados de dado alinhados logo acima ou abaixo?"""
    return any(
        other is not line
        and abs(other.box.x0 - line.box.x0) < 9
        and 9 < abs(other.box.y1 - line.box.y1) < 75
        and (ROLL.match(other.text) or ROLL_ROW.match(other.text) or ROLL_HEADER.match(other.text))
        for other in lines
    )


def _with_tables(lines: list[Line], page: int, vocabulary: Vocabulary) -> list[Line | Table]:
    rows = _visual_rows(lines)
    result: list[Line | Table] = []
    index = 0
    while index < len(rows):
        titled = len(rows[index]) == 1 and rows[index][0].main.font == TABLE_TITLE
        start = index
        titles = []
        if titled:
            while start < len(rows) and rows[start][0].main.font == TABLE_TITLE:
                titles += rows[start]
                start += 1
        end = _table_end(rows, start, titled)
        if end is None:
            result += rows[index]
            index += 1
            continue
        grid = _grid(rows[start:end], vocabulary)
        grid = [[fix_dice(cell) for cell in row] for row in grid]
        title = " ".join(line.text.strip() for line in titles)
        result.append(Table(title, grid[0], grid[1:], page))
        index = end
    return result


def _visual_rows(lines: list[Line]) -> list[list[Line]]:
    rows: list[list[Line]] = []
    for line in lines:
        same = rows and line.box.y1 - rows[-1][0].box.y1 < SAME_LINE
        if same and all(not _overlap(line.box, other.box) for other in rows[-1]):
            rows[-1].append(line)
        else:
            rows.append([line])
    return [sorted(row, key=lambda line: line.box.x0) for row in rows]


def _overlap(a: Rect, b: Rect) -> float:
    return max(0.0, min(a.x1, b.x1) - max(a.x0, b.x0))


def _is_text(line: Line) -> bool:
    return line.main.font in (BODY, LEAD)


def _table_end(rows: list[list[Line]], start: int, titled: bool) -> int | None:
    """Índice depois da última linha da tabela que começa em start, se houver uma."""
    window = rows[start : start + (5 if titled else 1)]
    first = next((i for i, row in enumerate(window) if len(row) > 1), None)
    if first is None or not all(_is_text(line) for row in window[: first + 1] for line in row):
        return None
    columns = _columns_of(rows[start:], limit=6)
    if len(columns) < 2:
        return None
    end, last = start, rows[start][0].box.y1
    multiple = 0
    while end < len(rows):
        row = rows[end]
        if row[0].box.y1 - last > MAX_GAP or not all(_is_text(line) for line in row):
            break
        if len(row) == 1 and not _fits(row[0], columns, header=end - start < 3):
            break
        multiple += len(row) > 1
        last = row[0].box.y1
        end += 1
    return end if multiple >= 3 else None


def _fits(line: Line, columns: list[Rect], header: bool) -> bool:
    """A linha cabe em uma coluna só, ou é um subtítulo curto dentro da tabela."""
    touched = [
        index for index, column in enumerate(columns)
        if _overlap(line.box, column) > 0.15 * min(line.box.x1 - line.box.x0, column.x1 - column.x0)
    ]  # fmt: skip
    if header or len(touched) <= 1:
        return True
    return False


def _columns_of(rows: list[list[Line]], limit: int | None = None) -> list[Rect]:
    """Junta as células que ocupam a mesma faixa horizontal."""
    chosen = []
    last = None
    for row in rows:
        if last is not None and row[0].box.y1 - last > MAX_GAP:
            break
        if not all(_is_text(line) for line in row):
            break
        last = row[0].box.y1
        if len(row) > 1:
            chosen.append(row)
        if limit and len(chosen) >= limit:
            break
    if not chosen:
        return []
    # O cabeçalho pode atravessar colunas; as linhas com mais células mandam.
    most = Counter(len(row) for row in chosen).most_common(1)[0][0]
    most = max(most, *(len(row) for row in chosen if len(row) <= most + 1))
    columns: list[Rect] = []
    for row in sorted(chosen, key=lambda row: -len(row)):
        if len(row) < most:
            continue
        for line in row:
            box = line.box
            touching = [column for column in columns if _overlap(column, box) > 0]
            if len(touching) > 1:
                continue
            if touching:
                old = touching[0]
                columns[columns.index(old)] = Rect(
                    min(old.x0, box.x0), 0, max(old.x1, box.x1), 0
                )
            else:
                columns.append(Rect(box.x0, 0, box.x1, 0))
    return sorted(columns, key=lambda column: column.x0)


def _grid(rows: list[list[Line]], vocabulary: Vocabulary) -> list[list[str]]:
    columns = _columns_of(rows)
    logical: list[list[list[Line]]] = []
    last = None
    numbered = _is_numbered(rows, columns)
    for index, row in enumerate(rows):
        base = max(line.box.y1 for line in row)
        opens_row = last is None or base - last > ROW_STEP
        if numbered and index:
            first = _column_index(row[0].box, columns) == 0
            opens_row = opens_row or (first and _looks_like_roll(row[0].text))
        if opens_row:
            logical.append([[] for _ in columns])
        for line in row:
            logical[-1][_column_index(line.box, columns)].append(line)
        last = base
    return [[_cell(lines, vocabulary) for lines in cells] for cells in logical]


def _is_numbered(rows: list[list[Line]], columns: list[Rect]) -> bool:
    """A primeira coluna traz o resultado do dado, então cada número abre uma linha."""
    first = [row[0] for row in rows if _column_index(row[0].box, columns) == 0]
    rolls = [line for line in first if re.match(r"^\s*\d{1,3}(\s*[-–]\s*\d{1,3})?\b", line.text)]
    return len(rolls) >= 4 and len(rolls) > 0.6 * len(first)


def _looks_like_roll(text: str) -> bool:
    return bool(re.search(r"\d|^\W*\w{1,2}\W*$", text))


def _column_index(box: Rect, columns: list[Rect]) -> int:
    overlaps = [_overlap(box, column) for column in columns]
    best = max(overlaps)
    if best > 0:
        return overlaps.index(best)
    center = box.center[0]
    distances = [min(abs(center - c.x0), abs(center - c.x1)) for c in columns]
    return distances.index(min(distances))


def _cell(lines: list[Line], vocabulary: Vocabulary) -> str:
    items: list[Run] = []
    for line in lines:
        items = join(items, [(text, "") for text, _ in runs(line)], vocabulary)
    return re.sub(r"\s+", " ", markdown(items))


def finish_tables(content: Iterable[tuple[Page, Line | Table]]) -> list[tuple[Page, Line | Table]]:
    """Junta a tabela que continua na coluna ou página seguinte e confere as faixas do dado."""
    result: list[tuple[Page, Line | Table]] = []
    for page, item in content:
        last = result[-1][1] if result else None
        if isinstance(item, Table) and isinstance(last, Table) and _continues(last, item):
            rows = item.rows
            if die_of(item.columns[0]) is None:
                rows = [item.columns, *rows]
            result[-1] = (result[-1][0], replace(last, rows=last.rows + rows))
        else:
            result.append((page, item))
    return [(page, _repaired(item) if isinstance(item, Table) else item) for page, item in result]


def _continues(table: Table, following: Table) -> bool:
    """A primeira parte não chega ao fim do dado, e a segunda não recomeça do 1."""
    faces = die_of(table.columns[0]) if table.columns else None
    if faces is None or len(table.columns) != len(following.columns):
        return False
    if following.title and following.title != table.title:
        return False
    if die_of(following.columns[0]) is None:
        first = following.columns[0]
    else:
        first = following.rows[0][0] if following.rows else ""
    last = re.search(r"(\d+)\D*$", table.rows[-1][0])
    start = re.match(r"\D*(\d+)", first)
    if last is None or start is None:
        return False
    return int(last[1]) % faces != 0 and int(start[1]) > 1


def _repaired(table: Table) -> Table:
    columns = [i for i, header in enumerate(table.columns) if die_of(header)]
    if not columns or len({die_of(table.columns[i]) for i in columns}) != 1:
        return table
    cells = [row[i] for i in columns for row in table.rows]
    rolls = repair_rolls(cells, die_of(table.columns[columns[0]]) or 0)
    if rolls is None:
        return table
    rows = [list(row) for row in table.rows]
    for index, roll in enumerate(rolls):
        rows[index % len(rows)][columns[index // len(rows)]] = roll
    return replace(table, rows=rows)
