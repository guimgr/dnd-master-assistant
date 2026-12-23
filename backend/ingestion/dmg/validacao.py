"""Confere os registros do Livro do Mestre com as tabelas do próprio livro."""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator

from app.schemas.registros import InstalacaoBastiao, ItemMagico
from ingestion.estrutura import Section
from ingestion.layout import Box, Table
from ingestion.numeros import die_of
from ingestion.registro import Record, slug
from ingestion.texto import plain

# Quantidades na leitura conferida. Uma diferença mostra que um registro se perdeu ou sobrou.
EXPECTED = {
    "armadilha": 8,
    "bencao": 14,
    "contagio": 3,
    "criatura": 2,
    "equipamento": 15,
    "equipamento_cerco": 10,
    "instalacao_bastiao": 29,
    "item_magico": 350,
    "perigo": 12,
    "veneno": 14,
}
CROSS_CHECKED = {"instalacao_bastiao", "item_magico"}
RANDOM_ITEMS = re.compile(r"^(?:Arcanos|Bélicos|Religiosos|Utilitários) — (?P<rarity>.+)$")
PLURAL = {
    "Comuns": "Comum",
    "Incomuns": "Incomum",
    "Raros": "Raro",
    "Muito Raros": "Muito raro",
    "Lendários": "Lendário",
}
# A tabela de instalações e as descrições dão nomes diferentes à mesma ordem.
SAME_ORDER = {"Criação": "Criar"}
ROLL = re.compile(r"^(\d+)(?:\s*[-–]\s*(\d+))?$")


def validate(root: Section, records: list[Record]) -> list[str]:
    """Anota os problemas em cada registro e devolve os que valem para o livro todo."""
    by_category: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        by_category[record.category].append(record)
    problems = [
        f"{category}: {len(by_category[category])} registros, esperados {expected}"
        for category, expected in EXPECTED.items()
        if len(by_category[category]) != expected
    ]
    repeated = [key for key, count in Counter(r.key for r in records).items() if count > 1]
    problems += [f"chave repetida: {key}" for key in repeated]
    problems += _check_items(root, by_category["item_magico"])
    problems += _check_facilities(root, by_category["instalacao_bastiao"])
    problems += _check_budget(root)
    for table in _tables(root):
        problems += _check_rolls(table)
    return problems


def _tables(root: Section) -> Iterator[Table]:
    for section in root.walk():
        blocks = list(section.blocks)
        while blocks:
            block = blocks.pop(0)
            if isinstance(block, Table):
                yield block
            elif isinstance(block, Box):
                blocks = block.blocks + blocks


def _check_items(root: Section, items: Iterable[Record]) -> list[str]:
    """Todo item sorteável tem descrição, e a raridade da descrição é a da tabela."""
    listed: dict[str, dict[str, str]] = defaultdict(dict)
    for table in _tables(root):
        match = RANDOM_ITEMS.match(table.title)
        if not match:
            continue
        rarity = PLURAL[match["rarity"]]
        for row in table.rows:
            name = plain(row[-1])
            listed[_words(name)][rarity] = name
    by_name = {_base(_words(record.name)): record for record in items}
    missing = []
    found: dict[str, set[str]] = defaultdict(set)
    for name, rarities in listed.items():
        record = next((by_name[key] for key in _candidates(name) if key in by_name), None)
        if record is None:
            missing.append(f"item das tabelas sem descrição: {next(iter(rarities.values()))}")
            continue
        found[record.key] |= set(rarities)
    for record in items:
        content: ItemMagico = record.content
        read = set(content.raridades)
        if read == {"Artefato"}:
            continue  # Artefatos não são sorteados.
        expected = found.get(record.key, set())
        if not expected:
            record.problems.append(("raridades", content.raridade_texto, "ausente das tabelas"))
        elif read and read != expected:
            record.problems.append(
                ("raridades", content.raridade_texto, ", ".join(sorted(expected)) + " (tabelas)")
            )
    return missing


def _words(name: str) -> str:
    """As tabelas trocam "de" por "da" em alguns nomes."""
    return re.sub(r"-d[aeo]s?(?=-)", "", slug(name))


def _base(name: str) -> str:
    """ "arma-1-2-ou-3" e "pedra-boa-sorte-pedra-sorte" sem o complemento."""
    return re.sub(r"-1-2-ou-3$|-pedra-sorte$", "", name)


def _candidates(name: str) -> Iterator[str]:
    """O nome da tabela, com cada vez menos complementos: "poção de cura (maior)"."""
    parts = name.split("-")
    for size in range(len(parts), 0, -1):
        yield "-".join(parts[:size])


def _check_facilities(root: Section, facilities: Iterable[Record]) -> list[str]:
    table = next((t for t in _tables(root) if "Instalação Especial" in t.columns), None)
    if table is None or any(len(row) != 4 for row in table.rows):
        return ["tabela de instalações especiais não foi lida"]
    listed = {slug(plain(row[1])): [plain(cell).rstrip("*.") for cell in row] for row in table.rows}
    for record in facilities:
        content: InstalacaoBastiao = record.content
        row = listed.pop(slug(record.name), None)
        if row is None:
            record.problems.append(("nome", record.name, "ausente da tabela de instalações"))
            continue
        level, _, requirement, order = row
        for name, read, expected in (
            ("nivel", str(content.nivel), level),
            ("pre_requisito", content.pre_requisito or "Nenhum", requirement),
            ("ordem", content.ordem, SAME_ORDER.get(order, order)),
        ):
            if read != expected:
                record.problems.append((name, read, f"{expected} (tabela)"))
    return [f"instalação da tabela sem descrição: {name}" for name in sorted(listed)]


def _check_budget(root: Section) -> list[str]:
    """A provisão de XP cresce com o nível e com a dificuldade, sem falhas de leitura."""
    table = next((t for t in _tables(root) if t.title == "Provisão de XP por Personagem"), None)
    cells = [[cell.replace(".", "") for cell in row] for row in table.rows] if table else []
    if not cells or any(len(row) != 4 or not all(map(str.isdecimal, row)) for row in cells):
        return ["provisão de XP: a tabela tem números ilegíveis"]
    rows = [[int(cell) for cell in row] for row in cells]
    problems = []
    if [row[0] for row in rows] != list(range(1, 21)):
        problems.append("provisão de XP: níveis fora de ordem")
    for before, row in zip([[0, 0, 0, 0], *rows], rows, strict=False):
        if not row[1] < row[2] < row[3] or any(
            a >= b for a, b in zip(before[1:], row[1:], strict=True)
        ):
            problems.append(f"provisão de XP: valores suspeitos no nível {row[0]}")
    return problems


def _check_rolls(table: Table) -> list[str]:
    """As faixas do dado cobrem todos os resultados, uma vez cada."""
    columns = [i for i, header in enumerate(table.columns) if die_of(header)]
    if not columns:
        return []
    results: list[list[int]] = []
    for index in columns:
        faces = die_of(table.columns[index])
        results.append([])
        for row in table.rows:
            cell = row[index].strip()
            match = ROLL.match(cell)
            if match:
                low, high = int(match[1]) or faces, int(match[2] or match[1]) or faces
                results[-1] += range(low, high + 1)
            elif cell not in ("", "—"):
                return []  # "4 ou menos": faixa aberta, sem conta a fazer.
    # As colunas dividem o mesmo dado ou são sorteios separados.
    whole = list(range(1, faces + 1))
    if sorted(sum(results, [])) == whole or all(sorted(column) == whole for column in results):
        return []
    return [f"tabela {table.title!r}, página do PDF {table.page}: faixas do d{faces} com falha"]
