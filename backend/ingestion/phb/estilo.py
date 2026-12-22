"""Tipografia do Livro do Jogador."""

from ingestion.layout import Style
from ingestion.pdf import Line, Page

PAGE_OFFSET = 6
FIRST_PAGE, LAST_PAGE = 10, 383
# Ficha em branco e mapa dos planos: imagens com rótulos soltos, sem texto corrido.
SKIPPED_PAGES = {40, 41, 351}

FOOTER_TOP = 750
SHADOW = 0xBCBEC0
WHITE = 0xFFFFFF


def heading_level(line: Line) -> int | None:
    span = line.main
    if span.font == "WolpePegasus-Regular":
        return 1 if span.size == 38 else 2
    if span.font == "MrsEavesOT-Roman":
        if span.size >= 18:
            return 3
        return 4 if span.size >= 14.5 else 5
    if span.font == "ScalaSansCaps-Bold":
        return 6
    return None


def is_noise(line: Line, page: Page) -> bool:
    span = line.main
    if line.box.y0 > FOOTER_TOP or span.font.startswith("Modesto"):
        return True
    if span.font == "WolpePegasus-Regular":
        # Cada título é impresso duas vezes: sombra e letra. O número do capítulo fica fora.
        return span.size < 30 or span.color in (SHADOW, 0x292829)
    return span.font == "DaiVernonMisdirect"


def split_at_heading(page: Page, level: int) -> bool:
    """Nos antecedentes, cada título abre uma faixa com campos à esquerda e texto à direita."""
    return 184 <= page.number <= 191 and level == 3


STYLE = Style(heading_level, is_noise, split_at_heading)
