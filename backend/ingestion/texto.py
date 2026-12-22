"""Junção de linhas em parágrafos, com negrito e itálico em Markdown."""

import re
from collections import Counter
from collections.abc import Iterable

from ingestion.pdf import Line

Run = tuple[str, str]

WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
BROKEN = re.compile(r"([^\W\d_]+(?:-[^\W\d_]+)*)-$")
STARTS_WORD = re.compile(r"^[^\W\d_]+(?:-[^\W\d_]+)*")


class Vocabulary:
    """Palavras do próprio livro, para decidir se um hífen no fim da linha é da palavra."""

    def __init__(self, lines: Iterable[str]) -> None:
        self._counts: Counter[str] = Counter()
        for line in lines:
            text = line.rstrip()
            words = WORD.findall(text)
            if text.endswith("-"):
                words = words[:-1]  # A última palavra está cortada.
            self._counts.update(word.lower() for word in words)

    def keeps_hyphen(self, left: str, right: str) -> bool:
        hyphenated = self._counts[f"{left}-{right}".lower()]
        return hyphenated > 0 and hyphenated >= self._counts[f"{left}{right}".lower()]


def runs(line: Line) -> list[Run]:
    return [(span.text, _style(span.font)) for span in line.spans]


def _style(font: str) -> str:
    return ("**" if "Bold" in font else "") + ("*" if "Ital" in font else "")


def join(current: list[Run], following: list[Run], vocabulary: Vocabulary) -> list[Run]:
    """Emenda duas linhas do mesmo parágrafo."""
    if not current:
        return list(following)
    left = "".join(text for text, _ in current).rstrip()
    right = "".join(text for text, _ in following).lstrip()
    broken, start = BROKEN.search(left), STARTS_WORD.match(right)
    result = _trim_end(current)
    if broken and right.startswith("-"):
        # "Meia-" seguido de "-luz": o hífen é repetido na quebra de linha.
        following = [(following[0][0].lstrip()[1:], following[0][1]), *following[1:]]
        return result + _trim_start(following)
    if broken and start:
        if not vocabulary.keeps_hyphen(broken[1], start[0]):
            text, style = result[-1]
            result[-1] = (text[:-1], style)
        return result + _trim_start(following)
    # Travessão e barra no fim da linha seguem as regras normais de espaço.
    return [*result, (" ", ""), *_trim_start(following)]


def _trim_end(items: list[Run]) -> list[Run]:
    result = list(items)
    while result and not result[-1][0].strip():
        result.pop()
    if result:
        result[-1] = (result[-1][0].rstrip(), result[-1][1])
    return result


def _trim_start(items: list[Run]) -> list[Run]:
    result = list(items)
    while result and not result[0][0].strip():
        result.pop(0)
    if result:
        result[0] = (result[0][0].lstrip(), result[0][1])
    return result


def markdown(items: list[Run]) -> str:
    """Une trechos de mesmo estilo e deixa os espaços fora dos marcadores."""
    merged: list[Run] = []
    for text, style in items:
        text = re.sub(r"\s+", " ", text).replace("*", "\\*")
        if merged and (merged[-1][1] == style or not text.strip()):
            merged[-1] = (merged[-1][0] + text, merged[-1][1])
        elif text:
            merged.append((text, style))
    parts = []
    for text, style in merged:
        core = text.strip()
        if not core:
            parts.append(" ")
            continue
        before = " " if text[0] == " " else ""
        after = " " if text[-1] == " " else ""
        parts.append(f"{before}{style}{core}{style[::-1]}{after}")
    return re.sub(r" {2,}", " ", "".join(parts)).strip()


def plain(text: str) -> str:
    """Texto sem os marcadores de estilo."""
    return re.sub(r"(?<!\\)\*+", "", text).replace("\\*", "*")
