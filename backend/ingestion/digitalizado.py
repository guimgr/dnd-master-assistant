"""Páginas digitalizadas: usa a imagem para descobrir o papel de cada linha do OCR.

O texto invisível de um PDF digitalizado não traz fonte nem estilo. Aqui cada linha
recebe uma fonte fictícia (TITLE, BODY...), e o resto da importação funciona como
nos livros com texto nativo.
"""

import os
import re
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import median

from ingestion.pdf import Fill, Line, Page, PdfBook, Raster, Rect, Span

BODY, LEAD, NOISE, TABLE_TITLE = "Ocr", "Ocr-BoldItal", "Ocr-Noise", "Ocr-TableTitle"
FIELD = "Ocr-Bold"
HEADINGS = {1: "Ocr-H1", 2: "Ocr-H2", 3: "Ocr-H3", 4: "Ocr-H4"}

# Tamanho que o texto teria em pontos, para juntar os títulos de duas linhas.
SIZES = {HEADINGS[1]: 24, HEADINGS[2]: 12, HEADINGS[3]: 9.5, HEADINGS[4]: 7, TABLE_TITLE: 8.5}

DARK = 390  # soma de R, G e B
# Altura das letras miúdas. O corpo da letra sozinho engana: o marcador de lista vem pequeno.
SMALL_PRINT = 7.5
LINE_HEIGHT = 9
SIDEBAR_COLOR = "quadro"
SIDEBAR_WIDTH = 232
SIDEBAR_LIGHT = 741  # O papel branco soma 765.
# Abertura de parágrafo em destaque: "Nome da Regra. O texto segue..."
OPENING = re.compile(r"^((?:[A-ZÀ-Ú“\"(][^.!?]{1,60}))([.!?]) (?=[A-ZÀ-Ú“\"])")
# Campos que ocupam uma linha própria nas fichas.
FIELD_LABEL = re.compile(
    r"^(?:Gatilho|Duração|Classe de Armadura|Pontos de Vida|Pré-requisitos?|Ordem|Contratados?"
    r"|Espaço(?: da Instalação)?):(?= )"
)
SMALL_WORDS = {
    "a", "à", "ao", "aos", "as", "às", "com", "como", "da", "das", "de", "do", "dos", "e", "em",
    "na", "nas", "no", "nos", "o", "os", "ou", "para", "pela", "pelo", "por", "que", "sem", "sob",
    "um", "uma", "um(a)",
}  # fmt: skip


@dataclass(frozen=True)
class Ink:
    capital: int  # altura da primeira letra, em pontos de imagem
    glyph: int  # altura mediana das letras
    stroke: float  # espessura média do traço
    colored: bool


def interpret_book(path: Path, total: int) -> list[Page]:
    """Interpreta todas as páginas em paralelo, porque cada uma precisa ser desenhada."""
    # O Windows aceita no máximo 61 processos.
    workers = min(max(1, (os.cpu_count() or 2) - 1), 16)
    numbers = [range(start, total + 1, workers) for start in range(1, workers + 1)]
    with ProcessPoolExecutor(workers) as pool:
        parts = pool.map(_interpret_some, [path] * workers, numbers)
        return sorted((page for part in parts for page in part), key=lambda page: page.number)


def _interpret_some(path: Path, numbers: range) -> list[Page]:
    pdf = PdfBook(path)
    try:
        return [interpret(pdf.page(number), pdf.raster(number)) for number in numbers]
    finally:
        pdf.close()


def interpret(page: Page, image: Raster) -> Page:
    """Endireita as linhas e marca títulos, tabelas e ruído."""
    lines = [line for line in page.lines if line.text.strip()]
    roles = [_role(line, image) for line in lines]
    straight = _straighten(lines)
    result = [restyled(line, role) for line, role in zip(straight, roles, strict=True)]
    boxes = [
        box for line, role in zip(lines, roles, strict=True)
        if role in (TABLE_TITLE, HEADINGS[3], HEADINGS[4]) and (box := _sidebar(line.box, image))
    ]  # fmt: skip
    fills = tuple(Fill(SIDEBAR_COLOR, box, (box,)) for box in _merged(boxes))
    return replace(page, lines=tuple(mark_openings(result)), fills=fills)


def _sidebar(title: Rect, image: Raster) -> Rect | None:
    """Área do quadro de fundo cinza que começa neste título, se houver."""
    if not (_tinted(title.x0, title.y1 + 1, image) and _tinted(title.x0, title.y1 + 20, image)):
        return None
    bottom = title.y1
    while bottom < 760 and any(_tinted(title.x0, bottom + step, image) for step in (3, 6, 9)):
        bottom += 3
    if bottom - title.y0 < 40:
        return None
    return Rect(title.x0 - 12, title.y0 - 4, title.x0 + SIDEBAR_WIDTH, bottom)


def _tinted(x: float, y: float, image: Raster) -> bool:
    """O fundo logo à esquerda do texto é cinza claro?"""
    values = []
    for row in range(int(y * image.scale), min(int((y + 3) * image.scale), image.height)):
        for column in range(int((x - 5) * image.scale), int((x - 2) * image.scale)):
            start = row * image.stride + column * 3
            values.append(sum(image.samples[start : start + 3]))
    return bool(values) and 660 < median(values) < SIDEBAR_LIGHT


def _merged(boxes: list[Rect]) -> list[Rect]:
    """Um título de duas linhas acha o mesmo quadro duas vezes."""
    return [
        box for box in boxes
        if not any(other is not box and other.contains(box.center) for other in boxes)
        or all(box.y0 <= other.y0 for other in boxes if other.contains(box.center))
    ]  # fmt: skip


def restyled(line: Line, role: str) -> Line:
    size = SIZES.get(role, line.main.size)
    span = Span(line.text.strip(), role, size, line.main.color, line.box)
    return replace(line, spans=(span,))


def is_capitals(text: str) -> bool:
    letters = re.findall(r"[^\W\d_]", text)
    if text == text.upper():
        return len(letters) >= 3
    if any(word.islower() and word not in ("com", "ou") for word in text.split()):
        return False
    # O OCR costuma trocar uma ou outra letra dos versaletes por minúscula.
    return len(letters) >= 6 and sum(letter.isupper() for letter in letters) >= len(letters) * 0.6


def _role(line: Line, image: Raster) -> str:
    text = line.text.strip()
    letters = len(re.findall(r"[^\W\d_]", text))
    if line.main.size < 6.6 and line.box.y1 - line.box.y0 < SMALL_PRINT and letters > 3:
        return NOISE  # créditos de ilustração
    if not is_capitals(text):
        return BODY
    ink = _measure(line.box, image)
    if ink.capital < 13 or ink.glyph < 9 or ink.stroke > 9:
        return BODY if letters <= 3 else NOISE  # legendas manuscritas
    if ink.capital >= 45:
        return HEADINGS[1]
    if ink.capital >= 24.5:
        return HEADINGS[2]
    if ink.stroke >= 3.9 and ink.capital < 19.5:
        return TABLE_TITLE
    return HEADINGS[3] if ink.capital >= 19.5 or ink.glyph >= 15 else HEADINGS[4]


def _measure(box: Rect, image: Raster) -> Ink:
    left, right = max(0, int(box.x0 * image.scale) - 2), int(box.x1 * image.scale) + 2
    top, bottom = max(0, int(box.y0 * image.scale) - 3), int(box.y1 * image.scale) + 4
    right, bottom = min(right, image.width), min(bottom, image.height)
    rows = []
    red = total = strokes = 0
    for y in range(top, bottom):
        start = y * image.stride
        row = image.samples[start + left * 3 : start + right * 3]
        dark = [r + g + b < DARK for r, g, b in zip(row[::3], row[1::3], row[2::3], strict=True)]
        rows.append(dark)
        total += sum(dark)
        strokes += sum(
            now and not before for before, now in zip([False, *dark], dark, strict=False)
        )
        red += sum(r - g for r, g, on in zip(row[::3], row[1::3], dark, strict=True) if on)
    heights, current = [], []
    for column in [*zip(*rows, strict=True), ()]:
        marks = [y for y, on in enumerate(column) if on]
        if marks:
            current += marks
        elif current:
            heights.append(max(current) - min(current) + 1)
            current = []
    if not heights:
        return Ink(0, 0, 0, False)
    return Ink(
        heights[0], sorted(heights)[len(heights) // 2], total / max(strokes, 1), red / total > 20
    )


def _straighten(lines: list[Line]) -> list[Line]:
    """Remove a inclinação da página e iguala a altura das linhas de texto."""
    wide = [line.box for line in lines if line.box.x1 - line.box.x0 > 120]
    slopes = [
        (b.x0 - a.x0) / (b.y0 - a.y0)
        for i, a in enumerate(wide)
        for b in wide[i + 1 :]
        if b.y0 - a.y0 > 80 and abs(b.x0 - a.x0) < 7
    ]
    slope = median(slopes) if len(slopes) > 20 else 0.0
    result = []
    for line in lines:
        shift = slope * (line.box.y0 - 390)
        box = line.box
        height = LINE_HEIGHT if box.y1 - box.y0 < 11 else box.y1 - box.y0
        moved = Rect(box.x0 - shift, box.y1 - height, box.x1 - shift, box.y1)
        result.append(replace(line, box=moved))
    return result


def mark_openings(lines: list[Line]) -> list[Line]:
    """Separa a abertura em destaque quando o recuo mostra que ali começa um parágrafo."""
    result = []
    for index, line in enumerate(lines):
        match = OPENING.match(line.text) if line.main.font == BODY else None
        field = FIELD_LABEL.match(line.text) if line.main.font == BODY else None
        if field:
            line = split_opening(line, field.end(), FIELD)
        elif match and (
            _is_title(match[1]) and _starts_paragraph(lines, index) or _hangs(lines, index)
        ):
            line = split_opening(line, match.end(2))
        result.append(line)
    return result


def split_opening(line: Line, position: int, font: str = LEAD) -> Line:
    text = line.text
    opening = replace(line.main, text=text[:position], font=font)
    return replace(line, spans=(opening, replace(line.main, text=text[position:], font=BODY)))


def _is_title(text: str) -> bool:
    words = re.sub(r" \([^)]*\)$", "", text).split()  # "Agilidade (muito rara)"
    return len(words) <= 9 and all(
        word.lower() in SMALL_WORDS or not word[:1].islower() for word in words
    )


def _hangs(lines: list[Line], index: int) -> bool:
    """Só as listas com abertura em negrito têm a primeira linha saliente."""
    box = lines[index].box
    below = [
        line.box for line in lines
        if 5 < line.box.y1 - box.y1 < 15 and -3 < line.box.x0 - box.x0 < 20
    ]  # fmt: skip
    return len(below) == 1 and 5 < below[0].x0 - box.x0 < 13


def _starts_paragraph(lines: list[Line], index: int) -> bool:
    """Compara o recuo com as linhas logo acima e logo abaixo, na mesma coluna."""
    box = lines[index].box
    column = [line.box for line in lines if abs(line.box.x0 - box.x0) < 20]
    before = max((b for b in column if b.y1 < box.y1 - 5), key=lambda b: b.y1, default=None)
    after = min((b for b in column if b.y1 > box.y1 + 5), key=lambda b: b.y1, default=None)
    if before and 5 < box.x0 - before.x0 < 13 and box.y1 < before.y1 + 40:
        return True
    return bool(after and 5 < abs(after.x0 - box.x0) < 13 and after.y1 < box.y1 + 15)
