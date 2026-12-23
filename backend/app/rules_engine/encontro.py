"""Dificuldade de um encontro de combate. Livro do Mestre, p. 114-115."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.rules_engine.base import Ref

REF = Ref("dmg", 115)

# Provisão de XP por personagem, do nível 1 ao 20: baixa, moderada e alta.
# Conferida com a imagem da página. O OCR lê errado a linha do nível 1.
PROVISAO = (
    (50, 75, 100), (100, 150, 200), (150, 225, 400), (250, 375, 500), (500, 750, 1_100),
    (600, 1_000, 1_400), (750, 1_300, 1_700), (1_000, 1_700, 2_100), (1_300, 2_000, 2_600),
    (1_600, 2_300, 3_100), (1_900, 2_900, 4_100), (2_200, 3_700, 4_700), (2_600, 4_200, 5_400),
    (2_900, 4_900, 6_200), (3_300, 5_400, 7_800), (3_800, 6_100, 9_800), (4_500, 7_200, 11_700),
    (5_000, 8_700, 14_200), (5_500, 10_700, 17_200), (6_400, 13_200, 22_000),
)  # fmt: skip


@dataclass(frozen=True)
class Dificuldade:
    baixa: int
    moderada: int
    alta: int
    xp: int
    # A menor provisão em que o XP das criaturas cabe. Vazia sem personagens ou sem criaturas.
    classificacao: str | None
    alertas: list[str]
    ref: Ref = REF


def avaliar(niveis: Sequence[int], criaturas: Sequence[tuple[str, int]]) -> Dificuldade:
    """`criaturas` traz o Nível de Desafio e o XP de cada uma."""
    baixa, moderada, alta = (sum(PROVISAO[nivel - 1][i] for nivel in niveis) for i in range(3))
    xp = sum(valor for _, valor in criaturas)
    classificacao = None
    if niveis and criaturas:
        faixas = (("Baixa", baixa), ("Moderada", moderada), ("Alta", alta))
        classificacao = next((nome for nome, valor in faixas if xp <= valor), "Acima da alta")
    alertas = []
    if niveis and len(criaturas) > 2 * len(niveis):
        alertas.append(
            "Mais de duas criaturas por personagem: inclua criaturas frágeis, que caiam rápido."
        )
    if sum(nivel_desafio == "0" for nivel_desafio, _ in criaturas) > len(niveis) > 0:
        alertas.append("Muitas criaturas de ND 0: o livro recomenda usar enxames no lugar delas.")
    if sem_xp := sum(valor == 0 and nivel != "0" for nivel, valor in criaturas):
        alertas.append(f"Criaturas sem XP informado: {sem_xp}. Elas não entram na conta.")
    return Dificuldade(baixa, moderada, alta, xp, classificacao, alertas)
