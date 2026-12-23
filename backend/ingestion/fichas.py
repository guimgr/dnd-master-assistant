"""Leitura das fichas de criatura (blocos de estatísticas)."""

import re
from dataclasses import dataclass, field, replace

from app.schemas.registros import AcaoCriatura, Atributo, Criatura, ValorAtributo
from ingestion.layout import Block, Box, Heading, Paragraph, Style, Table, build_blocks
from ingestion.pdf import Line, Page
from ingestion.texto import Vocabulary, join, markdown, plain

ATTRIBUTES: dict[str, Atributo] = {
    "For": "Força",
    "Des": "Destreza",
    "Con": "Constituição",
    "Int": "Inteligência",
    "Sab": "Sabedoria",
    "Car": "Carisma",
}
SCORE = re.compile(r"(For|Des|Con|Int|Sab|Car)\s*(\d+)\s*([+–−-]\s?\d+)\s*([+–−-]\s?\d+)")
TRAIT = re.compile(r"^\*{2,3}(.+?)[.:]?\*{2,3}[.:]?\s*(.*)$", re.S)
SUBITEM = re.compile(r"^\*\*(?!\*)")
CHALLENGE = re.compile(r"^(\S+)\s*\(XP ([\d.]+)")

WIDE_BLOCK = 300


@dataclass
class StatBlock:
    name: str
    page: int
    content: Criatura
    box: Box
    problems: list[tuple[str, str, str]] = field(default_factory=list)


def read_stat_block(box: Box, page: Page, style: Style, vocabulary: Vocabulary) -> StatBlock:
    left = min(line.box.x0 for line in box.lines)
    right = max(line.box.x1 for line in box.lines)
    # Fichas longas ocupam a página toda, em duas colunas.
    middle = (left + right) / 2 if right - left > WIDE_BLOCK else right
    lines = sorted(box.lines, key=lambda line: (line.box.x0 > middle, line.box.y0, line.box.x0))
    name = " ".join(line.text.strip() for line in lines if line.main.font == "ScalaSansCaps-Bold")
    lines = [line for line in lines if line.main.font != "ScalaSansCaps-Bold"]
    description = " ".join(line.text.strip() for line in lines if _is_description(line))
    lines = [line for line in lines if not _is_description(line)]

    scores, lines = _attributes(lines)
    start = next((i for i, line in enumerate(lines) if _section_level(line)), len(lines))
    fields, body = _fields(lines[:start], vocabulary), lines[start:]
    second = min((line.box.x0 for line in body if line.box.x0 > middle), default=right)
    blocks = build_blocks(
        [(page, line) for line in body],
        replace(style, heading_level=_section_level),
        vocabulary,
        lambda _page, x: second if x > middle else left,
    )

    return assemble(box, name, description, scores, fields, blocks)


def assemble(
    box: Box,
    name: str,
    description: str,
    scores: dict[Atributo, ValorAtributo],
    fields: dict[str, str],
    blocks: list[Block],
) -> StatBlock:
    """Junta as partes já lidas da ficha e preenche o quadro que aparece no livro."""
    actions: list[AcaoCriatura] = []
    section, opened = "", True
    for block in blocks:
        if isinstance(block, Heading):
            section = block.text
            opened = True
        elif isinstance(block, Paragraph):
            match = TRAIT.match(block.text)
            # Só em negrito, sem itálico, é parte da habilidade de cima: as magias "1/dia cada" e
            # os itens de uma lista, como os raios do observador.
            if match and not (SUBITEM.match(block.text) and actions and not opened):
                actions.append(AcaoCriatura(secao=section, nome=plain(match[1]), texto=match[2]))
            elif actions and not opened:
                actions[-1].texto += "\n\n" + block.text
            else:
                actions.append(AcaoCriatura(secao=section, nome="", texto=block.text))
            opened = False

    challenge = CHALLENGE.match(fields.get("ND", ""))
    content = Criatura(
        descricao=description,
        classe_armadura=fields.pop("CA", ""),
        iniciativa=fields.pop("Iniciativa", None),
        pontos_vida=fields.pop("PV", ""),
        deslocamento=fields.pop("Deslocamento", ""),
        atributos=scores,
        detalhes=fields,
        nivel_desafio=challenge[1] if challenge and challenge[1] != "Nenhum" else None,
        xp=int(challenge[2].replace(".", "")) if challenge else None,
        acoes=actions,
    )
    summary = [
        Paragraph(f"*{description}*", box.page),
        *(
            Paragraph(f"**{label}** {value}", box.page)
            for label, value in {
                "CA": content.classe_armadura,
                "Iniciativa": content.iniciativa,
                "PV": content.pontos_vida,
                "Deslocamento": content.deslocamento,
            }.items()
            if value
        ),
        _score_table(scores, box.page),
        *(Paragraph(f"**{label}** {value}", box.page) for label, value in fields.items()),
    ]
    box.title, box.blocks = name, [*summary, *blocks]
    return StatBlock(name, box.page, content, box, _check(content))


def _is_description(line: Line) -> bool:
    return line.main.color == 0x666465 and "Ital" in line.main.font


def _section_level(line: Line) -> int | None:
    return 6 if line.main.font == "ScalaSans-Caps" and line.main.size > 11 else None


def _attributes(lines: list[Line]) -> tuple[dict[Atributo, ValorAtributo], list[Line]]:
    header = [line for line in lines if line.text.split()[:1] in (["MOD"], ["SG"])]
    last = [line for line in lines if re.match(r"\s*Int\b", line.text)]
    if not header or not last:
        return {}, lines
    top, bottom = header[0].box.y0 - 3, last[0].box.y0 + 4
    rows = [
        line for line in lines
        if top <= line.box.y0 <= bottom and line not in header
    ]  # fmt: skip
    scores = {}
    # A tabela tem duas linhas de três atributos, lidas da esquerda para a direita.
    middle = last[0].box.y0 - 6
    rows.sort(key=lambda line: (line.box.y0 > middle, line.box.x0))
    for short, value, modifier, save in SCORE.findall(" ".join(line.text for line in rows)):
        scores[ATTRIBUTES[short]] = ValorAtributo(
            valor=int(value), modificador=signed(modifier), salvaguarda=signed(save)
        )
    return scores, [line for line in lines if not top <= line.box.y0 <= bottom]


def signed(text: str) -> int:
    return int(re.sub(r"[–−]", "-", text).replace(" ", ""))


def _fields(lines: list[Line], vocabulary: Vocabulary) -> dict[str, str]:
    fields: dict[str, list] = {}
    label = ""
    for line in lines:
        rest = []
        for span in line.spans:
            if "Bold" in span.font and span.text.strip():
                if rest and label:
                    fields[label] = join(fields[label], rest, vocabulary)
                label, rest = span.text.strip().rstrip(":"), []
                fields[label] = []
            else:
                rest.append((span.text, ""))
        if label:
            fields[label] = join(fields[label], rest, vocabulary)
    return {name: markdown(runs) for name, runs in fields.items()}


def _score_table(scores: dict[Atributo, ValorAtributo], page: int) -> Table:
    return Table(
        "",
        ["", *scores],
        [
            ["Valor", *(str(score.valor) for score in scores.values())],
            ["Modificador", *(f"{score.modificador:+d}" for score in scores.values())],
            ["Salvaguarda", *(f"{score.salvaguarda:+d}" for score in scores.values())],
        ],
        page,
    )


def _check(content: Criatura) -> list[tuple[str, str, str]]:
    """Contas que precisam fechar em toda ficha."""
    problems = []
    if len(content.atributos) != 6:
        problems.append(("atributos", str(len(content.atributos)), "6"))
    for name, score in content.atributos.items():
        expected = (score.valor - 10) // 2
        if score.modificador != expected:
            problems.append((f"atributos.{name}", f"{score.modificador:+d}", f"{expected:+d}"))
        if score.salvaguarda < score.modificador:
            problems.append((f"salvaguarda.{name}", str(score.salvaguarda), f"≥ {expected:+d}"))
    hit_points = re.match(r"^(\d+) \((\d+)d(\d+)(?:\s*([+–−-])\s*(\d+))?\)$", content.pontos_vida)
    if hit_points:
        total, dice, sides, sign, bonus = hit_points.groups()
        average = int(dice) * (int(sides) + 1) // 2
        average += int(bonus or 0) * (1 if sign == "+" else -1)
        if int(total) != max(average, 1):
            problems.append(("pontos_vida", content.pontos_vida, str(average)))
    initiative = re.match(r"^([+–−-]\d+) \((\d+)\)$", content.iniciativa or "")
    if initiative and int(initiative[2]) != 10 + signed(initiative[1]):
        problems.append(("iniciativa", content.iniciativa, str(10 + signed(initiative[1]))))
    for label, value in (
        ("classe_armadura", content.classe_armadura),
        ("pontos_vida", content.pontos_vida),
        ("deslocamento", content.deslocamento),
    ):
        if not re.search(r"\d", value):
            problems.append((label, value, "um número"))
    return problems
