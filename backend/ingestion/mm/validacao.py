"""Confere cada ficha com as contas do livro, o índice e as listas do apêndice B."""

import re
from collections import Counter
from collections.abc import Iterable, Iterator
from fractions import Fraction

from app.schemas.registros import Atributo, Criatura
from app.services.bestiario import kind_of
from ingestion.estrutura import Section
from ingestion.fichas import signed
from ingestion.registro import Record, slug
from ingestion.texto import plain

CROSS_CHECKED = {"criatura"}
Problem = tuple[str, str, str]

# Pontos de Experiência por Nível de Desafio, p. 8. No ND 0 a tabela diz "0 ou 10".
XP = {
    "0": 10, "1/8": 25, "1/4": 50, "1/2": 100, "1": 200, "2": 450, "3": 700, "4": 1100, "5": 1800,
    "6": 2300, "7": 2900, "8": 3900, "9": 5000, "10": 5900, "11": 7200, "12": 8400, "13": 10000,
    "14": 11500, "15": 13000, "16": 15000, "17": 18000, "18": 20000, "19": 22000, "20": 25000,
    "21": 33000, "22": 41000, "23": 50000, "24": 62000, "25": 75000, "26": 90000, "27": 105000,
    "28": 120000, "29": 135000, "30": 155000,
}  # fmt: skip
# Dado de Vida por Tamanho, p. 7.
HIT_DIE = {"minuscul": 4, "pequen": 6, "medi": 8, "grande": 10, "enorme": 12, "colossa": 20}
SIZE = re.compile("|".join(HIT_DIE))
HIT_POINTS = re.compile(r"^\d+ \((\d+)d(\d+)(?: ([+–-]) (\d+))?\)$")
DAMAGE = re.compile(r"(\d+) \((\d+)d(\d+)(?: ([+–-]) (\d+))?\)")
SKILLS: dict[str, Atributo] = {
    "Acrobacia": "Destreza", "Arcanismo": "Inteligência", "Atletismo": "Força",
    "Atuação": "Carisma", "Enganação": "Carisma", "Furtividade": "Destreza",
    "História": "Inteligência", "Intimidação": "Carisma", "Intuição": "Sabedoria",
    "Investigação": "Inteligência", "Medicina": "Sabedoria", "Natureza": "Inteligência",
    "Percepção": "Sabedoria", "Persuasão": "Carisma", "Prestidigitação": "Destreza",
    "Religião": "Inteligência", "Sobrevivência": "Sabedoria",
}  # fmt: skip
SKILL = re.compile(r"([A-ZÀ-Ú][\wà-ú ]+?) ([+–-]\d+)")
ALL_OF = re.compile(r"^(?P<group>.+) \(todos\)$")
# "Yuan-ti Mestiço (tipo 1)" aparece nas listas sem o tipo.
VARIANT = re.compile(r" \(tipo \d\)$")
# A lista de tipos (p. 379) chama de "Githyanki soldado" a ficha Githyanki Combatente (p. 173).
OTHER_NAMES = {"githyanki-soldado": "githyanki-combatente"}
TYPE_LISTS = "Monstros por Tipo de Criatura"
CHALLENGE_LISTS = "Monstros por Nível de Desafio"


def validate(root: Section, records: list[Record], index: dict[str, int]) -> list[str]:
    """Anota os problemas em cada registro e devolve os que valem para o livro todo."""
    for record in records:
        record.problems += check_numbers(record.content)
    repeated = [key for key, count in Counter(r.key for r in records).items() if count > 1]
    return [
        *(f"chave repetida: {key}" for key in repeated),
        *check_index(records, index),
        *check_lists(root, records),
    ]


def proficiency(challenge: str) -> int:
    """Bônus de Proficiência por Nível de Desafio, p. 8."""
    return max(2, 2 + (int(Fraction(challenge)) - 1) // 4)


def check_numbers(creature: Criatura) -> list[Problem]:
    """Contas que o próprio livro define e que valem para toda ficha."""
    if creature.nivel_desafio not in XP or len(creature.atributos) != 6:
        return [("nivel_desafio", creature.nivel_desafio or "", "um ND da tabela da p. 8")]
    bonus = proficiency(creature.nivel_desafio)
    return [
        *_check_challenge(creature, bonus),
        *_check_hit_points(creature),
        *_check_saves(creature, bonus),
        *_check_skills(creature, bonus),
        *_check_damage(creature),
    ]


def _check_challenge(creature: Criatura, bonus: int) -> Iterator[Problem]:
    allowed = {XP[creature.nivel_desafio]} | ({0} if creature.nivel_desafio == "0" else set())
    if creature.xp not in allowed:
        yield "xp", str(creature.xp), str(XP[creature.nivel_desafio])
    text = creature.detalhes["ND"]
    match = re.search(r"BP \+(\d+)", text)
    if not match or int(match[1]) != bonus:
        yield "detalhes/ND", text, f"BP +{bonus}"


def _check_hit_points(creature: Criatura) -> Iterator[Problem]:
    match = HIT_POINTS.match(creature.pontos_vida)
    if not match:
        yield "pontos_vida", creature.pontos_vida, "média e fórmula com dados"
        return
    dice, sides = int(match[1]), int(match[2])
    extra = int(match[4] or 0) * (-1 if match[3] in ("-", "–") else 1)
    expected = dice * creature.atributos["Constituição"].modificador
    if extra != expected:
        yield "pontos_vida", creature.pontos_vida, f"{dice}d{sides} {expected:+d}"
    # "Médio ou Pequeno" usa o dado de um dos dois. Em um enxame, vale o tamanho do conjunto.
    sizes = {HIT_DIE[size] for size in SIZE.findall(slug(creature.descricao))}
    if sides not in sizes:
        yield "pontos_vida", creature.pontos_vida, f"d{max(sizes, default=0)} pelo tamanho"


def _check_saves(creature: Criatura, bonus: int) -> Iterator[Problem]:
    for name, score in creature.atributos.items():
        if score.salvaguarda not in (score.modificador, score.modificador + bonus):
            expected = f"{score.modificador:+d} ou {score.modificador + bonus:+d}"
            yield f"atributos/{name}/salvaguarda", f"{score.salvaguarda:+d}", expected
    dexterity = creature.atributos["Destreza"].modificador
    match = re.match(r"^([+–-]\d+) \((\d+)\)$", creature.iniciativa or "")
    allowed = [dexterity + bonus * times for times in range(3)]
    if not match or signed(match[1]) not in allowed:
        yield "iniciativa", creature.iniciativa or "", " ou ".join(f"{v:+d}" for v in allowed)


def _check_skills(creature: Criatura, bonus: int) -> Iterator[Problem]:
    skills = {
        name: signed(value) for name, value in SKILL.findall(creature.detalhes.get("Perícias", ""))
    }
    for name, value in skills.items():
        attribute = SKILLS.get(name)
        if attribute is None:
            yield "detalhes/Perícias", name, "uma perícia do livro"
            continue
        base = creature.atributos[attribute].modificador
        if value not in (base + bonus, base + 2 * bonus):
            yield "detalhes/Perícias", f"{name} {value:+d}", f"{base + bonus:+d}"
    wisdom = creature.atributos["Sabedoria"].modificador
    expected = 10 + skills.get("Percepção", wisdom)
    match = re.search(r"Percepção passiva (\d+)", creature.detalhes.get("Sentidos", ""))
    if not match or int(match[1]) != expected:
        read = match[1] if match else ""
        yield "detalhes/Sentidos", f"Percepção passiva {read}", str(expected)


def _check_damage(creature: Criatura) -> Iterator[Problem]:
    """O número antes dos dados é a média deles."""
    for position, action in enumerate(creature.acoes):
        for match in DAMAGE.finditer(plain(action.texto)):
            total, dice, sides = int(match[1]), int(match[2]), int(match[3])
            extra = int(match[5] or 0) * (-1 if match[4] in ("-", "–") else 1)
            expected = max(dice * (sides + 1) // 2 + extra, 1)
            if total != expected:
                yield f"acoes/{position}/texto", match[0], f"{expected} de média"


def check_index(records: Iterable[Record], index: dict[str, int]) -> list[str]:
    """Todo nome do índice (p. 3-4) tem ficha, na página que ele indica."""
    problems = []
    remaining = {slug(name): (name, page) for name, page in index.items()}
    for record in records:
        entry = remaining.pop(slug(record.name), None)
        printed = record.page - 3
        if entry is None:
            record.problems.append(("nome", record.name, "ausente do índice"))
        elif entry[1] != printed:
            record.problems.append(("pagina", str(printed), f"{entry[1]} (índice)"))
    problems += [f"no índice, sem ficha: {name}, p. {page}" for name, page in remaining.values()]
    return problems


def check_lists(root: Section, records: list[Record]) -> list[str]:
    """O tipo e o ND de cada ficha são os das listas do apêndice B."""
    problems = []
    for title, name, read in (
        (TYPE_LISTS, "descricao", lambda creature: kind_of(creature.descricao)),
        (CHALLENGE_LISTS, "nivel_desafio", lambda creature: creature.nivel_desafio),
    ):
        # Um nome pode estar em duas listas: o empiriano é Celestial ou Ínfero.
        listed: dict[str, set[str]] = {}
        groups: dict[str, set[str]] = {}
        for section in root.find(title).children:
            value = section.title.removeprefix("ND ")
            for paragraph in section.paragraphs():
                match = ALL_OF.match(paragraph.text)
                target = groups if match else listed
                key = slug(match["group"] if match else paragraph.text)
                target.setdefault(OTHER_NAMES.get(key, key), set()).add(value)
        found = set()
        for record in records:
            key = slug(VARIANT.sub("", record.name))
            group = slug(record.section.parent.title if record.section.parent else "")
            section = slug(record.section.title)
            expected = listed.get(key) or groups.get(section) or groups.get(group)
            found.add(key)
            if expected is None:
                record.problems.append((name, read(record.content), f"ausente da lista {title}"))
            elif read(record.content) not in expected:
                found_value = read(record.content) or ""
                record.problems.append((name, found_value, f"{' ou '.join(expected)} (apêndice B)"))
        problems += [f"{title}: {key} não tem ficha" for key in sorted(listed.keys() - found)]
    return problems
