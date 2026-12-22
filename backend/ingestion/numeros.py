"""Conserta números que o OCR trocou, quando a própria página permite saber qual é o certo.

Só há conserto automático em dois casos: a notação de dados ("TdiO" só pode ser 1d10) e as
tabelas de sorteio, em que as faixas precisam cobrir todos os resultados do dado, sem falha.
"""

import re
from collections.abc import Sequence
from functools import lru_cache

FACES = (3, 4, 6, 8, 10, 12, 20, 100)
DIE = re.compile(r"(?<![\w])([\dTtIilÍíJ|]{0,3})[dD]([\diIlLTOoZzYjJº]{1,6})(?![\wà-ú])")
LETTERS = str.maketrans(
    {c: "1" for c in "TtIilÍíJ|LYj"} | {c: "0" for c in "Ooº"} | {"Z": "2", "z": "2"}
)
READINGS = ("11", "17", "1", "7", "12")  # O que costuma virar "N", "W", "n" e parecidos
MAX_CHANGE = 1.4


def fix_dice(text: str) -> str:
    """1dl0, TdiO e Td6 são leituras erradas de 1d10 e 1d6."""

    def repaired(match: re.Match[str]) -> str:
        count = match[1].translate(LETTERS)
        faces = _faces(match[2])
        if (
            faces is None
            or not (count or match[0][0] == "d")
            or not re.search(r"\d", match[0])
            and not count
        ):
            return match[0]
        if count.startswith("11") and len(count) > 1:
            count = count[1:]
        return f"{count}d{faces}"

    return DIE.sub(repaired, text)


def _faces(text: str) -> int | None:
    digits = text.translate(LETTERS)
    if digits.startswith("0"):
        return None
    for candidate in (
        digits,
        re.sub(r"1+", "1", digits),
        re.sub(r"0+", "0", re.sub(r"1+", "1", digits)),
    ):
        if int(candidate) in FACES:
            return int(candidate)
    return None


def die_of(header: str) -> int | None:
    """Número de faces, quando o cabeçalho da coluna é um dado."""
    match = re.match(r"^\W*1d(\d+)\b", fix_dice(header))
    return int(match[1]) if match and int(match[1]) in FACES else None


def repair_rolls(cells: Sequence[str], faces: int) -> list[str] | None:
    """Faixas de 1 até faces mais parecidas com o que foi lido, ou None se nada se encaixa."""
    count = len(cells)
    blank = sum(not cell.strip() for cell in cells)
    if not 1 < count <= faces or blank > 0.85 * count or any("ou" in cell for cell in cells):
        return None
    opening = re.match(r"^(\d+)\s*[-–]\s*\d+$", cells[0].strip())
    if opening and int(opening[1]) != 1:
        return None
    best: list[dict[int, tuple[float, int]]] = [{0: (0.0, 0)}]
    for index, cell in enumerate(cells):
        level: dict[int, tuple[float, int]] = {}
        remaining = count - index - 1
        for before, (cost, _) in best[-1].items():
            for end in range(before + 1, faces - remaining + 1):
                change = _change(cell, before + 1, end, faces)
                if change > MAX_CHANGE:
                    continue
                total = cost + change
                if end not in level or total < level[end][0]:
                    level[end] = (total, before)
        if not level:
            return None
        best.append(level)
    if faces not in best[-1] or best[-1][faces][0] > 0.9 * blank + 0.1 * count + 1.3:
        return None
    result = []
    end = faces
    for index in range(count, 0, -1):
        start = best[index][end][1]
        if not cells[index - 1].strip() and end - start > 5 and blank > 1:
            return None
        result.append(_range(start + 1, end, faces))
        end = start
    return result[::-1]


def _range(start: int, end: int, faces: int) -> str:
    def number(value: int) -> str:
        return f"{value % 100:02d}" if faces == 100 else str(value)

    return number(start) if start == end else f"{number(start)}-{number(end)}"


@lru_cache(maxsize=200_000)
def _change(cell: str, start: int, end: int, faces: int) -> float:
    read = re.sub(r"[–—=]", "-", re.sub(r"[\s.,'*\\º°]", "", cell))
    if not read:
        return 0.9 + 0.02 * min(end - start - 1, 20)
    expected = _range(start, end, faces)
    if read == expected:
        return 0.0
    variants = [(read, 0.0)]
    letters = re.search(r"[A-Za-z|\]\[]+", read)
    if letters:
        variants += [
            (read[: letters.start()] + reading + read[letters.end() :], 0.2) for reading in READINGS
        ]
    return min(extra + _distance(variant, expected) for variant, extra in variants)


def _distance(a: str, b: str) -> int:
    previous = list(range(len(b) + 1))
    for i, left in enumerate(a, 1):
        current = [i]
        for j, right in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (left != right)))
        previous = current
    return previous[-1]
