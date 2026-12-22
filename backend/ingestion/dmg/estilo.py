"""Formato das páginas do Livro do Mestre. Os números são páginas do PDF."""

from ingestion.digitalizado import HEADINGS, NOISE, TABLE_TITLE
from ingestion.layout import Style
from ingestion.pdf import Line, Page

PAGE_OFFSET = 1
FIRST_PAGE, LAST_PAGE = 5, 380
# Planilhas em branco, ilustrações e mapas: imagens com rótulos soltos, sem texto corrido.
FORMS = {15, 38, 61, 96, 129, 131, 133, 220, 354}
PICTURES = {5, 21, 51, 81, 105, 127, 154, 159, 162, 173, 176, 212, 213, 333, *range(366, 381)}
# Títulos em letra grande e cinza, que o OCR não lê bem.
CHAPTERS = {
    6: "O Básico",
    22: "Conduzindo o Jogo",
    52: "Caixa de Ferramentas do DM",
    106: "Criando Aventuras",
    128: "Criando Campanhas",
    174: "Cosmologia",
    214: "Tesouro",
    334: "Bastiões",
    355: "Glossário do Conhecimento",
    366: "Mapas",
}
CHAPTER_BOTTOM = 100
MAPS = {
    366: "Acampamento de Caravana",
    367: "Aldeia da Encruzilhada",
    368: "Casa Assombrada",
    369: "Cavernas Vulcânicas",
    370: "Covil do Dragão",
    371: "Cripta Subterrânea",
    372: "Esconderijo da Masmorra",
    373: "Estalagem à Beira da Estrada",
    374: "Fazenda",
    375: "Fortaleza",
    376: "Mansão",
    377: "Mina",
    378: "Navio",
    379: "Toca no Subterrâneo",
    380: "Torre do Mago",
}
SKIPPED_PAGES = FORMS | PICTURES

# Tabelas que ocupam as duas colunas de texto: (topo, base) em pontos.
WIDE_TABLES = {
    29: [(38, 225)],
    39: [(480, 712)],
    56: [(560, 700)],
    58: [(36, 330)],
    85: [(0, 760)],
    137: [(355, 700)],
    147: [(40, 100)],
    149: [(50, 700)],
    338: [(0, 600)],
    343: [(36, 172)],
    348: [(330, 690)],
}
# Páginas de tabelas em três colunas, em vez de duas.
THREE_COLUMNS = {327, 328, 329, 330, 331, 332}


def heading_level(line: Line) -> int | None:
    font = line.main.font
    if font == TABLE_TITLE:
        return 5
    return next((level for level, name in HEADINGS.items() if name == font), None)


def is_noise(line: Line, page: Page) -> bool:
    return line.main.font == NOISE


STYLE = Style(heading_level, is_noise, lambda page, level: False, open_gap=6)
