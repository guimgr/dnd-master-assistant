"""Extrai os registros do Livro do Jogador a partir da árvore de seções."""

import re
from collections.abc import Callable, Iterator

from pydantic import ValidationError

from app.schemas.registros import (
    CONTENT_MODELS,
    Caracteristica,
    Categoria,
    Equipamento,
    OpcaoClasse,
    Traco,
)
from ingestion.estrutura import Section, export_blocks, export_table, to_text
from ingestion.fichas import StatBlock
from ingestion.layout import Paragraph, Table
from ingestion.registro import Record, slug
from ingestion.texto import plain

CODE = "phb"

FIELD = re.compile(r"\*\*(?P<label>[^*]+?):?\*\*:?\s*(?P<value>.*?)(?=\s\*\*[^*]+?:\*\*|$)", re.S)
TRAIT = re.compile(r"^\*{2,3}(?P<name>[^*]+?)[.:]?\*{2,3}[.:]?\s*(?P<text>.*)$", re.S)
LEVEL = re.compile(r"^Nível (\d+): (.+)$")
SPELL = re.compile(
    r"^(?:(?P<level>\d)[º°] Círculo, (?P<school>\w+)|Truque de (?P<cantrip>\w+))"
    r" \((?P<classes>.+)\)$"
)
FEAT = re.compile(
    r"^Talento (?:de )?(?P<category>[^(]+?)(?: \(Pré-requisitos?: (?P<requirement>.+)\))?$"
)
PRICE = re.compile(r"^(?P<name>.+?) \((?P<price>[\d.]+ P[CPEOL]|[Vv]aria)\)$")
# Na tabela, só a posição mostra que estas linhas são tipos de sela.
SADDLES = {"Exótica", "Militar", "Viagem"}
COIN = {"PC": 1, "PP": 10, "PE": 50, "PO": 100, "PL": 1000}


def money(text: str | None) -> int | None:
    """Valor em peças de cobre."""
    match = re.search(r"([\d.]+)\+?(?: ou mais)? (P[CPEOL])\b", text or "")
    return int(match[1].replace(".", "")) * COIN[match[2]] if match else None


def fields_of(section: Section) -> dict[str, str]:
    """Campos no formato "**Rótulo:** valor", um ou mais por parágrafo."""
    fields: dict[str, str] = {}
    for paragraph in section.paragraphs():
        if paragraph.text.startswith("**") and not paragraph.text.startswith("***"):
            for match in FIELD.finditer(paragraph.text):
                fields.setdefault(match["label"].strip(), plain(match["value"]).strip())
    return fields


def traits_of(section: Section) -> list[Traco]:
    """Parágrafos que começam com um nome em negrito e itálico, com os que os seguem."""
    traits: list[Traco] = []
    for block in section.blocks:
        if not isinstance(block, Paragraph):
            continue
        match = TRAIT.match(block.text) if block.text.startswith("***") else None
        if match:
            traits.append(Traco(nome=match["name"], texto=match["text"]))
        elif traits:
            bullet = "• " if block.kind == "item" else ""
            traits[-1].texto += f"\n\n{bullet}{block.text}"
    return traits


def text_of(section: Section) -> str:
    return to_text(export_blocks(section.all_blocks()))


def extract(root: Section, stat_blocks: list[tuple[Section, StatBlock]]) -> list[Record]:
    records: list[Record] = []
    extractors: list[Callable[[Section], Iterator[Record]]] = [
        _classes, _class_options, _species, _backgrounds, _feats, _spells, _equipment, _glossary,
    ]  # fmt: skip
    for extractor in extractors:
        records += extractor(root)
    for section, block in stat_blocks:
        records.append(
            Record(CODE, "criatura", block.name, block.page, block.content, section,
                   blocks=block.box.blocks, problems=block.problems)
        )  # fmt: skip
    return records


def _record(
    category: Categoria, section: Section, name: str, data: dict, *, covers: bool = True
) -> Record:
    try:
        content = CONTENT_MODELS[category](**data)
    except ValidationError as error:
        raise ValueError(f"{category} {name!r}, página do PDF {section.page}: {error}") from error
    return Record(
        CODE, category, name, section.page, content, section,
        covers=list(section.walk()) if covers else [section],
        blocks=list(section.all_blocks()) if covers else list(section.blocks),
    )  # fmt: skip


# Classes


def _classes(root: Section) -> Iterator[Record]:
    chapter = root.find("Classes de Personagem")
    current: Section | None = None
    for section in chapter.children:
        if section.level == 2:
            current = section
            subclasses = next(
                child for child in section.children if child.title.startswith("Subclasses de")
            )
            yield _class(section, subclasses)
            for subclass in subclasses.children:
                yield _subclass(current.title, subclass)


def _class(section: Section, subclasses: Section) -> Record:
    basics = next(t for t in section.tables() if t.title.startswith("Traços Básicos"))
    progression = next(
        t for t in section.tables()
        if re.match(rf"Características d[eo] {section.title}\b", t.title) and len(t.rows) == 20
    )  # fmt: skip
    rows = {plain(label): plain(value) for label, value in basics.rows}
    features = next(
        child for child in section.children if child.title.startswith("Características de Classe")
    )
    data = {
        "dado_vida": int(re.search(r"[Dd](\d+)", rows["Dado de Ponto de Vida"])[1]),
        "atributo_primario": rows["Atributo Primário"],
        "salvaguardas": re.split(
            r" e |, ",
            _starting(rows, "Proficiência em Salvaguarda", "Proficiências em Salvaguarda"),
        ),
        "pericias": _starting(rows, "Proficiência em Perícia", "Proficiências em Perícia"),
        "armas": _starting(rows, "Proficiências com Arma", "Proficiência com Arma"),
        "armaduras": _starting(rows, "Treinamento com Armadura"),
        "ferramentas": _starting(rows, "Proficiências com Ferramenta", "Proficiência com Ferram"),
        "equipamento_inicial": rows["Equipamento Inicial"],
        "progressao": export_table(progression),
        "caracteristicas": _features(features),
        "subclasses": [f"{CODE}:subclasse:{slug(child.title)}" for child in subclasses.children],
    }
    record = _record("classe", section, section.title, data, covers=False)
    record.blocks = [*section.blocks]
    record.blocks += [table for table in (basics, progression) if table not in section.blocks]
    return record


def _starting(rows: dict[str, str], *prefixes: str) -> str | None:
    return next((value for label, value in rows.items() if label.startswith(prefixes)), None)


def _features(section: Section) -> list[Caracteristica]:
    return [
        Caracteristica(nivel=int(match[1]), nome=match[2], texto=text_of(child))
        for child in section.children
        if (match := LEVEL.match(child.title))
    ]


def _subclass(class_name: str, section: Section) -> Record:
    motto = next((p.text for p in section.paragraphs() if re.fullmatch(r"\*[^*]+\*", p.text)), "")
    data = {"classe": class_name, "lema": plain(motto), "caracteristicas": _features(section)}
    return _record("subclasse", section, section.title, data, covers=False)


def _class_options(root: Section) -> Iterator[Record]:
    for title, class_name, kind in (
        ("Opções de Invocações Místicas", "Bruxo", "Invocação Mística"),
        ("Opções de Metamagia", "Feiticeiro", "Metamagia"),
    ):
        for section in root.find(title).children:
            first = next(iter(section.paragraphs()), None)
            text = plain(first.text) if first else ""
            requirement = re.match(r"Pré-requisitos?: (.+)", text)
            cost = re.match(r"Custo: (.+)", text)
            data = {
                "classe": class_name,
                "tipo": kind,
                "pre_requisito": requirement[1] if requirement else None,
                "custo": cost[1] if cost else None,
            }
            yield _record("opcao_classe", section, section.title, data)
    maneuvers = root.find("Opções de Manobra")
    for trait in traits_of(maneuvers):
        yield Record(
            CODE, "opcao_classe", trait.nome, maneuvers.page,
            OpcaoClasse(classe="Guerreiro", tipo="Manobra", pre_requisito=None, custo=None),
            maneuvers,
            blocks=[Paragraph(text, maneuvers.page) for text in trait.texto.split("\n\n")],
        )  # fmt: skip


# Origens e talentos


def _species(root: Section) -> Iterator[Record]:
    for section in root.find("Descrições das Espécies").children:
        traits = next(child for child in section.children if child.title.startswith("Traços d"))
        fields = fields_of(traits)
        data = {
            "tipo_criatura": fields["Tipo de Criatura"],
            "tamanho": fields["Tamanho"],
            "deslocamento": fields["Deslocamento"],
            "tracos": traits_of(traits),
        }
        yield _record("especie", section, section.title, data)


def _backgrounds(root: Section) -> Iterator[Record]:
    for section in root.find("Origens dos Personagens").children:
        fields = fields_of(section)
        if "Valores de Atributo" not in fields:
            continue
        data = {
            "atributos": fields["Valores de Atributo"].split(", "),
            "talento": re.sub(r"\s*\(veja o capítulo 5\)", "", fields["Talento"]),
            "pericias": re.split(
                r", | e ",
                _starting(fields, "Proficiência em Perícia", "Proficiências em Perícia"),
            ),
            "ferramentas": _starting(fields, "Proficiência com Ferramenta"),
            "equipamento": fields["Equipamento"],
        }
        yield _record("antecedente", section, section.title, data)


def _feats(root: Section) -> Iterator[Record]:
    for group in root.find("Descrições dos Talentos").children:
        for section in group.children:
            paragraphs = section.paragraphs()
            match = FEAT.match(plain(paragraphs[0].text)) if paragraphs else None
            if not match:
                continue
            benefits = traits_of(section)
            data = {
                "categoria": match["category"],
                "pre_requisito": match["requirement"],
                "repetivel": any(trait.nome == "Repetível" for trait in benefits),
                "beneficios": [trait for trait in benefits if trait.nome != "Repetível"],
            }
            yield _record("talento", section, section.title, data)


# Magias


def _spells(root: Section) -> Iterator[Record]:
    for section in root.find("Descrições da Magias").children:
        header = " ".join(p.text for p in section.paragraphs()[:1])
        match = SPELL.match(plain(header))
        if not match:
            continue
        fields = fields_of(section)
        components = _starting(fields, "Componente")
        material = re.search(r"\bM\s*\((.+)\)", components, re.S)
        letters = re.sub(r"\(.*", "", components, flags=re.S)
        material_text = material[1] if material else None
        data = {
            "circulo": int(match["level"] or 0),
            "escola": match["school"] or match["cantrip"],
            "classes": match["classes"].split(", "),
            "tempo_conjuracao": fields["Tempo de Conjuração"],
            "ritual": "ritual" in fields["Tempo de Conjuração"].lower(),
            "alcance": fields["Alcance"],
            "verbal": "V" in letters,
            "somatico": "S" in letters,
            "material": material_text,
            "material_custo_pc": money(material_text),
            "material_consumido": bool(re.search(r"consum", material_text or "")),
            "duracao": fields["Duração"],
            "concentracao": fields["Duração"].startswith("Concentração"),
        }
        yield _record("magia", section, section.title, data)


# Equipamento


def _equipment(root: Section) -> Iterator[Record]:
    chapter = root.find("Equipamento")
    tables = {table.title: (section, table) for section in chapter.walk()
              for table in section.blocks if isinstance(table, Table) and table.title}  # fmt: skip
    yield from _weapons(*tables["Armas"])
    yield from _armor(*tables["Armaduras"])

    listed = {_item_id(row[0]): row for row in tables["Equipamento de Aventura"][1].rows}
    described = set()
    for section in chapter.walk():
        match = PRICE.match(section.title)
        if not match:
            continue
        described.add(_item_id(match["name"]))
        yield _described_item(section, match, listed.get(_item_id(match["name"])))
    for title, kind in (
        ("Equipamento de Aventura", "Equipamento de aventura"),
        ("Munição", "Munição"),
        ("Focos Arcanos", "Foco arcano"),
        ("Focos Druídicos", "Foco druídico"),
        ("Símbolos Sagrados", "Símbolo sagrado"),
        ("Montarias e Outros Animais", "Montaria"),
        ("Arreios, Apetrechos e Veículos de Tração", "Arreio ou veículo de tração"),
        ("Veículos Aéreos e Aquáticos", "Veículo"),
    ):
        section, table = tables[title]
        group = ""
        for row in table.rows:
            if not any(row[1:]):
                group = plain(row[0])
                continue
            values = {
                column: plain(value) for column, value in zip(table.columns, row, strict=True)
            }
            name = values.pop(table.columns[0])
            if _item_id(name) in described:
                continue
            if group == "Sela" and name in SADDLES:
                name = f"Sela ({name})"
            data = {
                "tipo": kind,
                "custo": _value(values.pop("Custo", None)),
                "peso": _value(values.pop("Peso", None)),
                "detalhes": {
                    label: value for label, value in values.items() if value not in ("", "—")
                },
            }
            data["custo_pc"] = money(data["custo"])
            record = _row_record(name, section, table, Equipamento(**data), row)
            if table.title == "Equipamento de Aventura":
                record.problems.append(("descricao", "ausente", "descrição do item no capítulo 6"))
            yield record


def _item_id(name: str) -> str:
    """O mesmo item aparece como "Pote, Ferro" na tabela e "Pote de Ferro" na descrição."""
    words = slug(re.sub(r" \(.*", "", plain(name))).split("-")
    return "-".join(word for word in words if word not in ("de", "da", "do", "para"))


def _described_item(section: Section, match: re.Match, listed: list[str] | None) -> Record:
    fields = fields_of(section)
    is_tool = "Usar Objeto" in fields or "Atributo" in fields
    price = match["price"]
    weight = fields.pop("Peso", None) or (plain(listed[1]) if listed else None)
    data = {
        "tipo": "Ferramenta" if is_tool else "Equipamento de aventura",
        "custo": price,
        "custo_pc": money(price),
        "peso": _value(weight),
        "detalhes": fields if is_tool else {},
    }
    record = _record("equipamento", section, match["name"], data)
    if listed and money(listed[2]) != money(price):
        record.problems.append(("custo", price, f"{listed[2]} (tabela)"))
    if not listed and not is_tool:
        record.problems.append(("tabela", "ausente", "item na tabela Equipamento de Aventura"))
    return record


def _value(text: str | None) -> str | None:
    return None if text in (None, "", "—") else text


def _groups(table: Table) -> Iterator[tuple[str, list[str]]]:
    group = ""
    for row in table.rows:
        if not any(row[1:]):
            group = plain(row[0])
        else:
            yield group, [plain(cell) for cell in row]


def _row_record(
    name: str, section: Section, table: Table, content: Equipamento, row: list[str]
) -> Record:
    single = Table(table.title, table.columns, [row], table.page)
    return Record(CODE, "equipamento", name, table.page, content, section, blocks=[single])


def _weapons(section: Section, table: Table) -> Iterator[Record]:
    for group, row in _groups(table):
        name, damage, properties, mastery, weight, cost = row
        parts = damage.rstrip(",").split(" ", 1)
        content = Equipamento(
            tipo=group,
            custo=_value(cost),
            custo_pc=money(cost),
            peso=_value(weight),
            dano=parts[0],
            tipo_dano=parts[1] if len(parts) > 1 else None,
            propriedades=[
                item.strip() for item in re.split(r",\s*(?![^()]*\))", properties)
                if item.strip() not in ("", "—")
            ],
            maestria=_value(mastery),
        )  # fmt: skip
        record = _row_record(name, section, table, content, row)
        if not re.fullmatch(r"\d+(d\d+)?", parts[0]) or not content.tipo_dano:
            record.problems.append(("dano", damage, "dado e tipo de dano"))
        if damage.endswith(",") or properties.endswith(","):
            record.problems.append(("texto", f"{damage} / {properties}", "sem vírgula no fim"))
        yield record


def _armor(section: Section, table: Table) -> Iterator[Record]:
    for group, row in _groups(table):
        name, armor_class, strength, stealth, weight, cost = row
        minimum = re.search(r"\d+", strength)
        timing = re.search(r"\((.+)\)", group)
        content = Equipamento(
            tipo=re.sub(r"\s*\(.*", "", group),
            custo=_value(cost),
            custo_pc=money(cost),
            peso=_value(weight),
            classe_armadura=armor_class,
            forca_minima=int(minimum[0]) if minimum else None,
            desvantagem_furtividade=stealth == "Desvantagem",
            detalhes={"Vestir e despir": timing[1]} if timing else {},
        )
        yield _row_record(name, section, table, content, row)


# Glossário


def _glossary(root: Section) -> Iterator[Record]:
    for section in root.find("Definições de Regras").children:
        match = re.match(r"^(.+?)(?: \[(.+)\])?$", section.title)
        category = "condicao" if match[2] == "Condição" else "glossario"
        yield _record(category, section, match[1], {"marcador": match[2]})
