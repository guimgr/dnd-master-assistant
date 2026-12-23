"""Extrai os registros do Livro do Mestre a partir da árvore de seções."""

import re
from collections.abc import Callable, Iterable, Iterator

from app.schemas.registros import Categoria, Raridade
from ingestion.campos import fields_of, make_record, money, traits_of
from ingestion.estrutura import Section
from ingestion.layout import Box, Paragraph, Table
from ingestion.leitura import Creature
from ingestion.registro import Record, slug
from ingestion.texto import plain

CODE = "dmg"

ITEMS = "Itens Mágicos de A a Z"
RARITY: dict[str, Raridade] = {
    "comum": "Comum",
    "incomum": "Incomum",
    "raro": "Raro",
    "rara": "Raro",
    "muito raro": "Muito raro",
    "muito rara": "Muito raro",
    "lendário": "Lendário",
    "lendária": "Lendário",
    "artefato": "Artefato",
}
ITEM = re.compile(
    r"^(?P<category>Anel|Arma|Armadura|Cajado|Cetro|Item maravilhoso|Pergaminho|Poção|Varinha)"
    r"(?: \((?P<subtype>[^)]+)\))?, (?P<rarity>.+?)"
    r"(?P<attunement> \(requer sintonização(?: por (?P<requirement>[^)]+))?\)?)?\.?$"
)
FACILITY = re.compile(r"^Instalação de nível (?P<level>\d+)$")
SEVERITY = re.compile(
    r"(?:armadilha|perigo) (?P<severity>mortal|incômod[ao])"
    r" \(níveis (?P<low>\d+) a (?P<high>\d+)\)",
    re.I,
)
TRAP = re.compile(r"armadilha (?:mortal|incômoda) \(", re.I)
HAZARD = re.compile(r"perigo (?:mortal|incômodo) \(", re.I)
POISON = re.compile(r"^Veneno de (?P<kind>contato|ferimento|inalação|ingestão)$")
PRICED = re.compile(r"^(?P<name>.+?) \((?P<price>[\d.]+ P[CPEOL])\)$")
SIEGE = re.compile(r"^Objeto (?P<size>\w+)$")
GIFT = re.compile(r"^Presente sobrenatural \((?P<kind>bênção|mercê)\)$")
DAMAGE = re.compile(r"^(?P<dice>\d+d\d+) (?P<kind>\w+)$")


def extract(
    root: Section, creatures: list[Creature], *, checked: bool = True
) -> tuple[list[Record], list[str]]:
    """Registros e avisos. Sem a leitura conferida, o que o OCR estragou fica de fora e é avisado.

    Com ela, uma falha é erro do programa e interrompe a importação.
    """
    records: list[Record] = []
    problems: list[str] = []

    def attempt(title: str, build: Callable[[], Iterable[Record]]) -> None:
        try:
            records.extend(build())
        except (LookupError, ValueError):
            if checked:
                raise
            problems.append(f"não foi possível ler: {title}")

    for title, pattern, build in TYPED:
        # Sem a leitura conferida os títulos de capítulo não são confiáveis. A linha que
        # classifica o registro é própria de cada tipo e basta para achá-lo no livro todo.
        for section, match in _typed(root.find(title) if checked else root, pattern):
            attempt(section.title, lambda b=build, s=section, m=match: [b(s, m)])
    attempt("Armas de Fogo e Explosivos", lambda: list(_firearms(root)))
    for creature in creatures:
        attempt(creature.name, lambda creature=creature: [_creature(root, creature)])
    return records, problems


def _creature(root: Section, creature: Creature) -> Record:
    section, box = _box_of(root, creature)
    record = make_record(CODE, "criatura", section, creature.name, creature.content, covers=False)
    record.page, record.blocks, record.covers = creature.page, box.blocks, []
    return record


def rarities(text: str) -> list[Raridade]:
    """Raridades de "incomum (+1), raro (+2) ou muito raro (+3)"."""
    if "variável" in text:
        return []
    parts = re.split(r", | ou ", re.sub(r" \([^)]*\)", "", text))
    return [RARITY[part.strip()] for part in parts]


def _typed(chapter: Section, pattern: re.Pattern) -> Iterator[tuple[Section, re.Match]]:
    """Subseções cuja primeira linha, em itálico, classifica o registro."""
    for section in chapter.walk():
        paragraphs = section.paragraphs()
        match = pattern.match(plain(paragraphs[0].text)) if paragraphs else None
        if match and paragraphs[0].text.startswith("*"):
            yield section, match


def _record(category: Categoria, section: Section, data: dict, name: str = "") -> Record:
    record = make_record(CODE, category, section, name or section.title, data)
    return record


def _item(section: Section, match: re.Match) -> Record:
    return _record("item_magico", section, {
        "categoria": match["category"],
        "subtipo": match["subtype"],
        "raridades": rarities(match["rarity"]),
        "raridade_texto": match["rarity"],
        "sintonizacao": bool(match["attunement"]),
        "sintonizacao_requisito": match["requirement"],
    })  # fmt: skip


def _facility(section: Section, match: re.Match) -> Record:
    fields = {name: value.rstrip(".") for name, value in fields_of(section).items()}
    requirement = fields["Pré-requisito"]
    return _record("instalacao_bastiao", section, {
        "nivel": int(match["level"]),
        "pre_requisito": None if requirement == "Nenhum" else requirement,
        "espaco": fields["Espaço"],
        "contratados": fields["Contratados"],
        "ordem": fields["Ordem"],
    })  # fmt: skip


def _severities(section: Section) -> list[dict]:
    return [
        {
            "gravidade": "mortal" if match["severity"] == "mortal" else "incômoda",
            "nivel_minimo": int(match["low"]),
            "nivel_maximo": int(match["high"]),
        }
        for match in SEVERITY.finditer(plain(section.paragraphs()[0].text))
    ]


def _trap(section: Section, _: re.Match) -> Record:
    fields = fields_of(section)
    return _record("armadilha", section, {
        "gravidades": _severities(section),
        "gatilho": fields["Gatilho"],
        "duracao": fields["Duração"],
    })  # fmt: skip


def _hazard(section: Section, _: re.Match) -> Record:
    return _record("perigo", section, {"gravidades": _severities(section)})


def _poison(section: Section, match: re.Match) -> Record:
    title = PRICED.match(section.title)
    return _record("veneno", section, {
        "tipo": match["kind"],
        "custo": title["price"],
        "custo_pc": money(title["price"]),
    }, title["name"])  # fmt: skip


def _siege(section: Section, match: re.Match) -> Record:
    fields = fields_of(section)
    # O texto corrido que vem depois da ação não faz parte dela.
    actions = [
        {"nome": trait.nome, "texto": trait.texto.split("\n\n")[0]} for trait in traits_of(section)
    ]
    return _record("equipamento_cerco", section, {
        "tamanho": match["size"],
        "classe_armadura": int(fields["Classe de Armadura"]),
        "pontos_vida": int(fields["Pontos de Vida"]),
        "acoes": actions,
    })  # fmt: skip


def _gift(section: Section, match: re.Match) -> Record:
    return _record("bencao", section, {"tipo": match["kind"]})


def _contagion(section: Section, _: re.Match) -> Record:
    return _record("contagio", section, {"efeitos": traits_of(section)})


def _firearms(root: Section) -> Iterator[Record]:
    chapter = root.find("Armas de Fogo e Explosivos")
    seen: set[str] = set()
    for owner in chapter.walk():
        for table in [block for block in owner.blocks if isinstance(block, Table)]:
            section = chapter.find("Explosivos" if "Explosivos" in table.title else "Armas de Fogo")
            for row in table.rows:
                values = dict(zip(table.columns, map(plain, row), strict=True))
                name = row[0]
                data = _explosive(values) if "Custo" in values else _firearm(table.title, values)
                if data is None or slug(name) in seen:
                    continue
                seen.add(slug(name))
                record = make_record(CODE, "equipamento", section, name, data, covers=False)
                record.page = table.page
                record.covers = []
                record.blocks = [Table(table.title, table.columns, [row], table.page)]
                record.blocks += _description(chapter, name)
                yield record


def _firearm(title: str, values: dict[str, str]) -> dict | None:
    damage = DAMAGE.match(values.get("Dano", ""))
    if damage is None:
        return None
    return {
        "tipo": "Arma de fogo " + ("futurista" if "Futurista" in title else "moderna"),
        "custo": None,
        "custo_pc": None,
        "peso": values["Peso"],
        "dano": damage["dice"],
        "tipo_dano": damage["kind"],
        "propriedades": re.split(r", (?![^()]*\))", values["Propriedades"]),
        "maestria": values["Maestria"],
    }


def _explosive(values: dict[str, str]) -> dict:
    cost = None if values["Custo"] == "—" else values["Custo"]
    return {"tipo": "Explosivo", "custo": cost, "custo_pc": money(cost), "peso": values["Peso"]}


def _description(chapter: Section, name: str) -> list[Paragraph]:
    """Regras do explosivo, que ficam em outra seção com o mesmo nome."""
    base = slug(re.sub(r" \(.*", "", name))
    for section in chapter.walk():
        if section.level == 4 and base in slug(section.title):
            return section.paragraphs()
        for paragraph in section.paragraphs():
            if paragraph.text.startswith("***") and slug(paragraph.text).startswith(base):
                return [paragraph]
    return []


def _box_of(root: Section, creature: Creature) -> tuple[Section, Box]:
    for section in root.walk():
        for block in section.blocks:
            if isinstance(block, Box) and block.title == creature.name:
                return section, block
    raise LookupError(f"Ficha não encontrada: {creature.name}")


# Capítulo, linha que classifica o registro logo abaixo do nome, e quem o monta.
TYPED: list[tuple[str, re.Pattern, Callable[[Section, re.Match], Record]]] = [
    (ITEMS, ITEM, _item),
    ("Bastiões", FACILITY, _facility),
    ("Exemplos de Armadilhas", TRAP, _trap),
    ("Exemplos de Perigos", HAZARD, _hazard),
    ("Exemplos de Venenos", POISON, _poison),
    ("Equipamento de Cerco", SIEGE, _siege),
    ("Presentes Sobrenaturais", GIFT, _gift),
    ("Contágios Mágicos", re.compile("^Contágio mágico$"), _contagion),
]
