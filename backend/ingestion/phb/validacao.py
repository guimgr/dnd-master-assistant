"""Confere os registros do Livro do Jogador com o próprio livro."""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable

from app.schemas.registros import Antecedente, Classe, Magia, Talento
from ingestion.estrutura import Section
from ingestion.registro import Record, slug
from ingestion.texto import plain

# Quantidades contadas nos índices e listas do livro (docs/SOURCE_COVERAGE.md).
EXPECTED = {
    "classe": 12,
    "subclasse": 48,
    "especie": 10,
    "antecedente": 16,
    "talento": 75,
    "magia": 391,
    "condicao": 15,
}
CROSS_CHECKED = {"antecedente", "classe", "criatura", "magia", "talento"}
SPELL_TABLE = re.compile(r"^(?:Truques \()?Magias de (?P<class>\w+) de (?:(\d)º Círculo|.*0.*)")


def validate(root: Section, records: list[Record]) -> list[str]:
    """Anota os problemas em cada registro e devolve os que valem para o livro todo."""
    by_category: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        by_category[record.category].append(record)

    unmatched = _check_spell_lists(root, by_category["magia"])
    _check_classes(by_category["classe"])
    unmatched += _check_feats(root, by_category["talento"])
    _check_backgrounds(root, by_category["antecedente"], by_category["talento"])

    problems = [
        f"{category}: {len(by_category[category])} registros, esperados {expected}"
        for category, expected in EXPECTED.items()
        if len(by_category[category]) != expected
    ]
    repeated = [key for key, count in Counter(r.key for r in records).items() if count > 1]
    return problems + unmatched + [f"chave repetida: {key}" for key in repeated]


def _check_spell_lists(root: Section, spells: Iterable[Record]) -> list[str]:
    """Cada magia aparece nas listas das classes, com círculo, escola e marcadores C, R e M."""
    listed: dict[str, dict[str, tuple[int, str, set[str]]]] = defaultdict(dict)
    for table in root.find("Classes de Personagem").tables():
        match = SPELL_TABLE.match(table.title)
        if not match:
            continue
        for name, school, special in table.rows:
            flags = set(re.findall(r"[CRM]", plain(special)))
            listed[slug(plain(name))][match["class"]] = (int(match[2] or 0), plain(school), flags)

    for record in spells:
        spell: Magia = record.content
        entries = listed.pop(slug(record.name), {})
        if set(entries) != set(spell.classes):
            record.problems.append(
                ("classes", ", ".join(spell.classes), f"{', '.join(entries) or 'nenhuma'} (listas)")
            )
        flags = {
            flag
            for flag, present in (
                ("C", spell.concentracao),
                ("R", spell.ritual),
                ("M", spell.material_custo_pc is not None),
            )
            if present
        }
        # Listas que concordam entre si viram uma só pendência.
        differences: dict[tuple[str, str, str], list[str]] = defaultdict(list)
        for class_name, (level, school, special) in entries.items():
            for name, read, expected in (
                ("circulo", str(spell.circulo), str(level)),
                ("escola", spell.escola, school),
                ("marcadores", _flags(flags), _flags(special)),
            ):
                if read != expected:
                    differences[name, read, expected].append(class_name)
        for (name, read, expected), classes in differences.items():
            record.problems.append((name, read, f"{expected} (lista de {', '.join(classes)})"))
    return [f"magia na lista de classe sem descrição: {name}" for name in sorted(listed)]


def _flags(flags: set[str]) -> str:
    return ", ".join(sorted(flags)) or "—"


def _check_classes(classes: Iterable[Record]) -> None:
    for record in classes:
        content: Classe = record.content
        names = {(item.nivel, slug(item.nome)) for item in content.caracteristicas}
        columns = content.progressao.colunas
        features = next(i for i, name in enumerate(columns) if name.startswith("Característica"))
        for expected_level, row in enumerate(content.progressao.linhas, start=1):
            bonus = str(2 + (expected_level - 1) // 4)
            if row[0] != str(expected_level):
                record.problems.append(("progressao.nivel", row[0], str(expected_level)))
            if row[1].lstrip("+") != bonus:
                record.problems.append((f"progressao.bonus.{expected_level}", row[1], bonus))
            for name in re.split(r",\s*(?![^()]*\))", plain(row[features])):
                known = {feature for level, feature in names if level <= expected_level}
                if _is_repeated(name) or slug(re.sub(r" \(.*", "", name)) in known:
                    continue
                record.problems.append(
                    (f"progressao.caracteristica.{expected_level}", name, "título no texto")
                )


def _is_repeated(name: str) -> bool:
    return name in ("", "—") or slug(name).startswith(("caracteristica-de-subclasse", "subclasse"))


def _check_feats(root: Section, feats: Iterable[Record]) -> list[str]:
    table = next(t for t in root.find("Talentos").tables() if t.title == "Lista de Talentos")
    listed = {slug(plain(name)): (plain(name), plain(category)) for name, category in table.rows}
    for record in feats:
        content: Talento = record.content
        name, category = listed.pop(slug(record.name), ("", "ausente"))
        if category != content.categoria:
            record.problems.append(("categoria", content.categoria, f"{category} (lista)"))
        if name and name.endswith("*") != content.repetivel:
            record.problems.append(("repetivel", str(content.repetivel), f"{name} (lista)"))
    return [f"talento na lista sem descrição: {name}" for name in sorted(listed)]


def _check_backgrounds(
    root: Section, backgrounds: Iterable[Record], feats: Iterable[Record]
) -> None:
    table = next(
        t for t in root.find("Criação de Personagens").tables()
        if t.title == "Valores de Atributo e Antecedentes"
    )  # fmt: skip
    listed: dict[str, set[str]] = defaultdict(set)
    for attribute, names in table.rows:
        for name in plain(names).split(", "):
            listed[slug(name)].add(plain(attribute))
    origin = {slug(feat.name) for feat in feats if feat.content.categoria == "Origem"}
    for record in backgrounds:
        content: Antecedente = record.content
        if listed[slug(record.name)] != set(content.atributos):
            expected = ", ".join(sorted(listed[slug(record.name)]))
            read = ", ".join(content.atributos)
            record.problems.append(("atributos", read, f"{expected} (p. 36)"))
        if slug(re.sub(r" \(.*", "", content.talento)) not in origin:
            record.problems.append(("talento", content.talento, "um talento de Origem"))
