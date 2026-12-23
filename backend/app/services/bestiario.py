"""Criaturas dos livros importados: a lista do Bestiário e os números que o combate usa."""

import re
import unicodedata
from collections.abc import Iterator
from typing import Any

from app.rules_engine.batalha import TIPOS_DE_DANO
from app.rules_engine.catalogo import Catalogo, Registro
from app.schemas.combate import (
    AcaoDados,
    ContadorDados,
    CriaturaDados,
    CriaturaDetalhe,
    MonstroLista,
)

MONSTER_BOOK = "mm"
MAX_COUNTERS = 30
HIT_POINTS = re.compile(r"^(\d+) \(\d+d\d+[^)]*\)$")
INITIATIVE = re.compile(r"^([+\-−–]?)(\d+)")
SIZES = {
    "minuscul": "Minúsculo", "pequen": "Pequeno", "medi": "Médio", "grande": "Grande",
    "enorme": "Enorme", "colossa": "Colossal", "imens": "Colossal",
}  # fmt: skip
KINDS = {
    "aberrac": "Aberração", "celestia": "Celestial", "constructo": "Constructo",
    "drag": "Dragão", "elementa": "Elemental", "feeric": "Feérico", "fera": "Fera",
    "gigante": "Gigante", "gosma": "Gosma", "humanoide": "Humanoide", "infero": "Ínfero",
    "infernal": "Ínfero", "monstruosidade": "Monstruosidade", "morto": "Morto-vivo",
    "planta": "Planta",
}  # fmt: skip
# O Livro dos Monstros chama de "agarrado" a condição que o Livro do Jogador importado chama de
# Imobilizado. O combate usa os nomes do Livro do Jogador.
CONDITION_NAMES = {"Agarrado": "Imobilizado"}
PER_DAY = re.compile(r"\((\d+)/dia(?:, ou (\d+)/dia no covil)?[^)]*\)", re.I)
RECHARGE = re.compile(r"\(recarga [^)]+\)", re.I)
LEGENDARY = re.compile(r"Usos de Ação Lendária:\W*(\d+)(?: \((\d+) no covil\))?", re.I)
DAILY_SPELLS = re.compile(r"^\W*(\d+)/dia(?: cada)?:\W*(.+)$", re.I | re.M)
OUTSIDE_PARENTHESES = re.compile(r",\s*(?![^()]*\))")


def list_monsters(catalogo: Catalogo) -> list[MonstroLista]:
    """Uma linha por criatura, também das que não têm números prontos para o combate."""
    return [_row(record) for record in unique(catalogo.listar("criatura"))]


def unique(records: list[Registro]) -> Iterator[Registro]:
    """Os animais do Livro do Jogador se repetem no Livro dos Monstros. Fica o do segundo."""
    known = {record.nome for record in records if record.ref.livro == MONSTER_BOOK}
    for record in records:
        if record.ref.livro == MONSTER_BOOK or record.nome not in known:
            yield record


def from_book(record: Registro) -> CriaturaDetalhe | None:
    """Só as que têm números prontos. As convocadas dependem de quem as chamou."""
    data = record.dados
    hit_points = HIT_POINTS.match(data["pontos_vida"])
    if record.rejeitado or not hit_points or not data["classe_armadura"].isdigit():
        return None
    details = data["detalhes"]
    attributes = ", ".join(
        f"{name} {item['valor']} ({_signed(item['modificador'])}, "
        f"salv. {_signed(item['salvaguarda'])})"
        for name, item in data["atributos"].items()
    )
    lines = [
        data["descricao"],
        attributes,
        *(f"{name}: {text}" for name, text in details.items()),
    ]
    return CriaturaDetalhe(
        chave=record.chave,
        ref=record.ref,
        dados=CriaturaDados(
            nome=record.nome,
            classe_armadura=int(data["classe_armadura"]),
            pv_maximo=int(hit_points[1]),
            bonus_iniciativa=_initiative(data["iniciativa"]),
            xp=data["xp"] or 0,
            nivel_desafio=data["nivel_desafio"] or "",
            deslocamento=data["deslocamento"],
            resistencias=_defenses(details.get("Resistências", "")),
            vulnerabilidades=_defenses(details.get("Vulnerabilidades", "")),
            imunidades=_defenses(details.get("Imunidades", "")),
            contadores=counters(data["acoes"]),
            acoes=[
                AcaoDados(
                    nome=item["nome"] or item["secao"], texto=item["texto"], secao=item["secao"]
                )
                for item in data["acoes"]
            ],
            detalhes="\n".join(lines),
        ),
    )


def counters(actions: list[dict[str, Any]]) -> list[ContadorDados]:
    """O que a ficha limita: ações lendárias, usos por dia e habilidades com recarga."""
    found: dict[str, ContadorDados] = {}
    for action in actions:
        name, text = action["nome"], action["texto"]
        base = name.split(" (")[0]
        if uses := LEGENDARY.search(text):
            lair = f" ({uses[2]} no covil)" if uses[2] else ""
            _count(found, f"Ações lendárias{lair}", int(uses[1]), "turno")
        if limit := PER_DAY.search(name):
            lair = f" ({limit[2]} no covil)" if limit[2] else ""
            _count(found, f"{base}{lair}", int(limit[1]))
        elif recharge := RECHARGE.search(name):
            _count(found, f"{base} {recharge[0].lower()}", 1)
        for amount, spells in DAILY_SPELLS.findall(text):
            for spell in OUTSIDE_PARENTHESES.split(spells):
                _count(found, spell.replace("*", "").strip(" ."), int(amount))
    return list(found.values())[:MAX_COUNTERS]


def _count(found: dict[str, ContadorDados], name: str, total: int, back: str = "manual") -> None:
    name = name[:1].upper() + name[1:]
    found.setdefault(name, ContadorDados(nome=name[:120], total=total, volta=back))


def kind_of(description: str) -> str:
    """Tipo da criatura. O de um enxame é o das criaturas que o formam."""
    words = _words(re.sub(r"^Enxame \S+", "", description.split(",")[0]))
    for word in words:
        for stem, kind in KINDS.items():
            if word.startswith(stem):
                return kind
    return ""


def sizes_of(description: str) -> list[str]:
    """ "Humanoide Médio ou Pequeno" tem os dois. Em um enxame, vale o tamanho do conjunto."""
    words = _words(description.split(",")[0])
    if words[:1] == ["enxame"]:
        words = words[:2]
    found = [size for word in words for stem, size in SIZES.items() if word.startswith(stem)]
    return list(dict.fromkeys(found))


def _row(record: Registro) -> MonstroLista:
    data = record.dados
    details = data["detalhes"]
    habitat = details.get("Habitat", "")
    return MonstroLista(
        chave=record.chave,
        nome=record.nome,
        ref=record.ref,
        descricao=data["descricao"],
        tipo=kind_of(data["descricao"]),
        tamanhos=sizes_of(data["descricao"]),
        nivel_desafio=data["nivel_desafio"],
        xp=data["xp"],
        classe_armadura=data["classe_armadura"],
        pontos_vida=data["pontos_vida"],
        habitats=[_capital(item.strip()) for item in OUTSIDE_PARENTHESES.split(habitat) if item],
        tesouro=details.get("Tesouro", ""),
        lendaria=any(LEGENDARY.search(action["texto"]) for action in data["acoes"]),
        rejeitado=record.rejeitado,
    )


def _defenses(text: str) -> list[str]:
    """Separa por vírgula. O que traz condição entre parênteses fica só no texto."""
    items = [_capital(item.strip()) for item in re.split(r"[,;]", text)]
    return [CONDITION_NAMES.get(item, item) for item in items if item and "(" not in item]


def _initiative(text: str | None) -> int:
    found = INITIATIVE.match(text or "")
    if not found:
        return 0
    return int(found[2]) * (-1 if found[1] in ("-", "−", "–") else 1)


def _signed(value: int) -> str:
    return f"{value:+d}"


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _words(text: str) -> list[str]:
    plain = unicodedata.normalize("NFD", text.lower())
    return re.findall(r"[a-z]+", "".join(c for c in plain if not unicodedata.combining(c)))


def known_defenses(names: list[str]) -> list[str]:
    """Os nomes que o dano consegue conferir."""
    return [name for name in names if name in TIPOS_DE_DANO]
