"""Leitura do PDF. Único módulo que conhece o PyMuPDF."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

PRIVATE_USE = range(0xF700, 0xF800)


@dataclass(frozen=True)
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def center(self) -> tuple[float, float]:
        return (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2

    def contains(self, point: tuple[float, float], margin: float = 0) -> bool:
        x, y = point
        return (
            self.x0 - margin <= x <= self.x1 + margin and self.y0 - margin <= y <= self.y1 + margin
        )


@dataclass(frozen=True)
class Span:
    text: str
    font: str
    size: float
    color: int
    box: Rect


@dataclass(frozen=True)
class Line:
    spans: tuple[Span, ...]
    box: Rect

    @property
    def text(self) -> str:
        return "".join(span.text for span in self.spans)

    @property
    def main(self) -> Span:
        """Primeiro trecho com conteúdo, que define o papel da linha."""
        return next((span for span in self.spans if span.text.strip()), self.spans[0])


@dataclass(frozen=True)
class Fill:
    """Área pintada, usada para achar linhas de tabela, quadros e fichas."""

    color: str
    box: Rect
    parts: tuple[Rect, ...]


@dataclass(frozen=True)
class Page:
    number: int
    width: float
    height: float
    lines: tuple[Line, ...]
    fills: tuple[Fill, ...] = field(default=())


@dataclass(frozen=True)
class Raster:
    """Imagem da página em RGB, com 8 bits por canal."""

    width: int
    height: int
    stride: int
    samples: bytes
    scale: float


def fix_glyphs(text: str) -> str:
    """Os títulos em versalete usam códigos privados: U+F7xx equivale a U+00xx."""
    return "".join(chr(ord(char) - 0xF700) if ord(char) in PRIVATE_USE else char for char in text)


class PdfBook:
    def __init__(self, path: Path) -> None:
        self._document = pymupdf.open(path)
        if self._document.needs_pass:
            raise ValueError("O PDF está protegido por senha.")

    def __len__(self) -> int:
        return len(self._document)

    def page(self, number: int) -> Page:
        page = self._document[number - 1]
        return Page(
            number=number,
            width=page.rect.width,
            height=page.rect.height,
            lines=tuple(_lines(page, page.mediabox.x0, -page.mediabox.y0)),
            fills=tuple(_fills(page)),
        )

    def pages(self) -> Iterator[Page]:
        return (self.page(number) for number in range(1, len(self) + 1))

    def render(self, number: int, target: Path, dpi: int = 110) -> None:
        self._document[number - 1].get_pixmap(dpi=dpi).save(target, jpg_quality=80)

    def raster(self, number: int, dpi: int = 150) -> Raster:
        image = self._document[number - 1].get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB)
        return Raster(image.width, image.height, image.stride, image.samples, dpi / 72)

    def close(self) -> None:
        self._document.close()


def _lines(page: pymupdf.Page, dx: float, dy: float) -> Iterator[Line]:
    """O texto vem na origem do papel; a imagem, na do recorte. dx e dy levam um ao outro."""

    def rect(box: tuple[float, float, float, float]) -> Rect:
        return Rect(box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)

    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    for block in page.get_text("dict", flags=flags)["blocks"]:
        for line in block.get("lines", []):
            # Créditos de ilustração são impressos na vertical.
            if line["dir"] != (1.0, 0.0):
                continue
            spans = tuple(
                Span(
                    text=fix_glyphs(span["text"]),
                    font=span["font"].split("+")[-1],
                    size=round(span["size"], 1),
                    color=span["color"],
                    box=rect(span["bbox"]),
                )
                for span in line["spans"]
            )
            if any(span.text.strip() for span in spans):
                yield Line(spans, rect(line["bbox"]))


def _fills(page: pymupdf.Page) -> Iterator[Fill]:
    for drawing in page.get_drawings():
        color = drawing.get("fill")
        if not color:
            continue
        parts = tuple(
            Rect(*(item[1] if item[0] == "re" else item[1].rect))
            for item in drawing["items"]
            if item[0] in ("re", "qu")
        )
        yield Fill("".join(f"{round(value * 255):02x}" for value in color),
                   Rect(*drawing["rect"]), parts)  # fmt: skip
