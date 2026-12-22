"""Divergências resolvidas pelo próprio livro, com registros inventados."""

from app.schemas.registros import Equipamento
from ingestion.conferencia import NOTE_TITLE, Decision, apply_decisions
from ingestion.registro import Record


def bread(*problems):
    content = Equipamento(tipo="Pão", custo="1 PP", custo_pc=10, peso=None)
    return Record("phb", "equipamento", "Broa", 7, content, None, problems=list(problems))


def test_decision_fixes_the_value_and_leaves_a_note():
    record = bread(("custo", "1 PP", "1 PC (tabela)"), ("peso", "", "1 kg"))
    decision = Decision("phb:equipamento:broa", "custo", "1 PP", "Ver p. 1.", {"custo": "1 PC"})
    assert apply_decisions([record], [decision]) == []
    assert record.content.custo == "1 PC"
    assert record.problems == [("peso", "", "1 kg")]
    assert record.blocks[-1].title == NOTE_TITLE
    assert record.blocks[-1].blocks[0].text == "Ver p. 1."


def test_decision_does_not_apply_to_another_reading():
    record = bread(("custo", "2 PP", "1 PC (tabela)"))
    decision = Decision("phb:equipamento:broa", "custo", "1 PP", "Ver p. 1.", {"custo": "1 PC"})
    assert len(apply_decisions([record], [decision])) == 1
    assert record.content.custo == "1 PP"
    assert record.problems and not record.blocks
