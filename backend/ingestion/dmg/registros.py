"""Extrai os registros do Livro do Mestre a partir da árvore de seções."""

import re
from collections.abc import Callable, Iterator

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
POISON = re.compile(r"^Veneno de (?P<kind>contato|ferimento|inalação|ingestão)$")
PRICED = re.compile(r"^(?P<name>.+?) \((?P<price>[\d.]+ P[CPEOL])\)$")
SIEGE = re.compile(r"^Objeto (?P<size>\w+)$")
GIFT = re.compile(r"^Presente sobrenatural \((?P<kind>bênção|mercê)\)$")
DAMAGE = re.compile(r"^(?P<dice>\d+d\d+) (?P<kind>\w+)$")


def extract(root: Section, creatures: list[Creature]) -> list[Record]:
    records: list[Record] = []
    extractors: list[Callable[[Section], Iterator[Record]]] = [
        _items, _facilities, _traps, _hazards, _poisons, _siege, _gifts, _contagions, _firearms,
    ]  # fmt: skip
    for extractor in extractors:
        records += extractor(root)
    for creature in creatures:
        section, box = _box_of(root, creature)
        record = make_record(
            CODE, "criatura", section, creature.name, creature.content, covers=False
        )
        record.page, record.blocks, record.covers = creature.page, box.blocks, []
        records.append(record)
    return records


def rarities(text: str) -> list[Raridade]:
    """Raridades de "incomum (+1), raro (+2) ou muito raro (+3)"."""
    if "variável" in text:
        return []
    parts = re.split(r", | ou ", re.sub(r" \([^)]*\)", "", text))
    return [RARITY[part.strip()] for part in parts]


def _typed(root: Section, title: str, pattern: re.Pattern) -> Iterator[tuple[Section, re.Match]]:
    """Subseções cuja primeira linha, em itálico, classifica o registro."""
    for section in root.find(title).walk():
        paragraphs = section.paragraphs()
        match = pattern.match(plain(paragraphs[0].text)) if paragraphs else None
        if match and paragraphs[0].text.startswith("*"):
            yield section, match


def _record(category: Categoria, section: Section, data: dict, name: str = "") -> Record:
    record = make_record(CODE, category, section, name or section.title, data)
    return record


def _items(root: Section) -> Iterator[Record]:
    for section, match in _typed(root, ITEMS, ITEM):
        yield _record("item_magico", section, {
            "categoria": match["category"],
            "subtipo": match["subtype"],
            "raridades": rarities(match["rarity"]),
            "raridade_texto": match["rarity"],
            "sintonizacao": bool(match["attunement"]),
            "sintonizacao_requisito": match["requirement"],
        })  # fmt: skip


def _facilities(root: Section) -> Iterator[Record]:
    for section, match in _typed(root, "Bastiões", FACILITY):
        fields = {name: value.rstrip(".") for name, value in fields_of(section).items()}
        requirement = fields["Pré-requisito"]
        yield _record("instalacao_bastiao", section, {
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


def _traps(root: Section) -> Iterator[Record]:
    for section, _ in _typed(root, "Exemplos de Armadilhas", SEVERITY):
        fields = fields_of(section)
        yield _record("armadilha", section, {
            "gravidades": _severities(section),
            "gatilho": fields["Gatilho"],
            "duracao": fields["Duração"],
        })  # fmt: skip


def _hazards(root: Section) -> Iterator[Record]:
    for section, _ in _typed(root, "Exemplos de Perigos", SEVERITY):
        yield _record("perigo", section, {"gravidades": _severities(section)})


def _poisons(root: Section) -> Iterator[Record]:
    for section, match in _typed(root, "Exemplos de Venenos", POISON):
        title = PRICED.match(section.title)
        yield _record("veneno", section, {
            "tipo": match["kind"],
            "custo": title["price"],
            "custo_pc": money(title["price"]),
        }, title["name"])  # fmt: skip


def _siege(root: Section) -> Iterator[Record]:
    for section, match in _typed(root, "Equipamento de Cerco", SIEGE):
        fields = fields_of(section)
        # O texto corrido que vem depois da ação não faz parte dela.
        actions = [
            {"nome": trait.nome, "texto": trait.texto.split("\n\n")[0]}
            for trait in traits_of(section)
        ]
        yield _record("equipamento_cerco", section, {
            "tamanho": match["size"],
            "classe_armadura": int(fields["Classe de Armadura"]),
            "pontos_vida": int(fields["Pontos de Vida"]),
            "acoes": actions,
        })  # fmt: skip


def _gifts(root: Section) -> Iterator[Record]:
    for section, match in _typed(root, "Presentes Sobrenaturais", GIFT):
        yield _record("bencao", section, {"tipo": match["kind"]})


def _contagions(root: Section) -> Iterator[Record]:
    for section, _ in _typed(root, "Contágios Mágicos", re.compile("^Contágio mágico$")):
        yield _record("contagio", section, {"efeitos": traits_of(section)})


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
