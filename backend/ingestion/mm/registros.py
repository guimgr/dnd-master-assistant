"""Registros do Livro dos Monstros: cada ficha com o habitat e o tesouro da sua seção."""

import re

from ingestion.estrutura import Section
from ingestion.fichas import StatBlock
from ingestion.registro import Record
from ingestion.texto import plain

CODE = "mm"
HABITAT = re.compile(r"^Habitat: (?P<habitat>.+?); Tesouro:? (?P<tesouro>.+?)\.?$")


def extract(root: Section, stat_blocks: list[StatBlock]) -> list[Record]:
    owners = {id(block): section for section in root.walk() for block in section.blocks}
    records = []
    for stat_block in stat_blocks:
        section = owners[id(stat_block.box)]
        content = stat_block.content.model_copy(deep=True)
        content.detalhes |= habitat_of(section)
        records.append(
            Record(CODE, "criatura", stat_block.name, stat_block.page, content, section,
                   blocks=stat_block.box.blocks, problems=stat_block.problems)
        )  # fmt: skip
    return records


def habitat_of(section: Section) -> dict[str, str]:
    """ "**Habitat:** floresta; **Tesouro:** nenhum" fica abaixo do nome do monstro ou do grupo."""
    current: Section | None = section
    while current is not None:
        for paragraph in current.paragraphs():
            match = HABITAT.match(plain(paragraph.text))
            if match:
                return {"Habitat": match["habitat"], "Tesouro": match["tesouro"]}
        current = current.parent
    return {}
