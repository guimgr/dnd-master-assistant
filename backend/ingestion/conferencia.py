"""Divergências resolvidas relendo o livro ou por escolha de quem usa o aplicativo.

Cada decisão cita as páginas e aparece no registro como uma nota, separada do texto do livro. O que
ninguém decidiu continua pendente no aplicativo.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from ingestion.layout import Box, Paragraph
from ingestion.registro import Record

NOTE_TITLE = "Nota da conferência (não é texto do livro)"


@dataclass(frozen=True)
class Decision:
    key: str
    field: str
    read: str  # Valor lido na divergência: se o livro mudar, a decisão deixa de valer.
    reason: str
    # Caminho no conteúdo ("atributos/Sabedoria/modificador") e o valor certo. Um par troca só
    # aquele trecho do texto.
    changes: dict[str, Any] = field(default_factory=dict)


def apply_decisions(records: Iterable[Record], decisions: Iterable[Decision]) -> list[str]:
    """Aplica as decisões e devolve as que não encontraram a divergência que resolviam."""
    by_key = {record.key: record for record in records}
    unused = []
    for decision in decisions:
        record = by_key.get(decision.key)
        solved = [
            problem for problem in (record.problems if record else [])
            if problem[:2] == (decision.field, decision.read)
        ]  # fmt: skip
        if record is None or not solved:
            unused.append(f"decisão sem divergência: {decision.key}, {decision.field}")
            continue
        record.problems = [problem for problem in record.problems if problem not in solved]
        if decision.changes:
            content = record.content.model_dump()
            for path, value in decision.changes.items():
                _set(content, path.split("/"), value)
            record.content = type(record.content).model_validate(content)
        note = Paragraph(decision.reason, record.page, "paragrafo", record.page)
        record.blocks = [*record.blocks, Box("quadro", NOTE_TITLE, record.page, [note])]
    return unused


def _set(content: Any, path: list[str], value: Any) -> None:
    for name in path[:-1]:
        content = content[int(name) if isinstance(content, list) else name]
    if path[-1] not in content:
        raise KeyError(path[-1])
    if isinstance(value, tuple):
        value = content[path[-1]].replace(*value)
    content[path[-1]] = value
