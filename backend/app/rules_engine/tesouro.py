"""Tesouro aleatório. Livro do Mestre, p. 120, 121, 217, 218 e 326."""

from dataclasses import dataclass

from app.rules_engine.base import Ref
from app.rules_engine.sorteio import Dado, Jogada, jogar

REF_DINHEIRO = Ref("dmg", 120)
REF_RARIDADE = Ref("dmg", 218)
REF_TEMA = Ref("dmg", 326)
REF_VALOR = Ref("dmg", 217)

# ND mínimo da linha, jogada, média que o livro imprime e moeda.
INDIVIDUAL = (
    (0, "3d6", 10, "PO"),
    (5, "2d8 × 10", 90, "PO"),
    (11, "2d10 × 10", 110, "PL"),
    (17, "2d8 × 100", 900, "PL"),
)
# ND mínimo, jogada, média, moeda e quantos itens mágicos.
COVIL = (
    (0, "2d4 × 100", 500, "PO", "1d4 − 1"),
    (5, "8d10 × 100", 4_400, "PO", "1d3"),
    (11, "8d8 × 1.000", 36_000, "PO", "1d4"),
    (17, "6d10 × 10.000", 330_000, "PO", "1d6"),
)
RARIDADES = ("Comum", "Incomum", "Raro", "Muito raro", "Lendário")
# Nível mínimo e o maior resultado do d100 para cada raridade, na ordem acima. 0 = não sai.
RARIDADE_POR_NIVEL = (
    (1, (54, 91, 100, 0, 0)),
    (5, (30, 81, 98, 100, 0)),
    (11, (11, 34, 70, 93, 100)),
    (17, (0, 0, 20, 64, 100)),
)
TEMAS = ("Arcanos", "Bélicos", "Utilitários", "Religiosos")
VALOR = {"Comum": 100, "Incomum": 400, "Raro": 4_000, "Muito raro": 40_000, "Lendário": 200_000}


@dataclass(frozen=True)
class Dinheiro:
    # Vazia quando a pessoa pediu a média.
    jogada: Jogada | None
    # Uma jogada vale para um grupo de criaturas semelhantes, multiplicada por quantas são.
    criaturas: int
    total: int
    moeda: str
    ref: Ref = REF_DINHEIRO


def _linha(tabela, nivel: int):
    return next(linha for linha in reversed(tabela) if nivel >= linha[0])


def dinheiro_individual(nd: int, criaturas: int, dado: Dado, *, media: bool = False) -> Dinheiro:
    _, expressao, valor_medio, moeda = _linha(INDIVIDUAL, nd)
    jogada = None if media else jogar(expressao, dado)
    valor = jogada.total if jogada else valor_medio
    return Dinheiro(jogada, criaturas, valor * criaturas, moeda)


def dinheiro_de_covil(nd: int, dado: Dado, *, media: bool = False) -> Dinheiro:
    _, expressao, valor_medio, moeda, _ = _linha(COVIL, nd)
    jogada = None if media else jogar(expressao, dado)
    return Dinheiro(jogada, 1, jogada.total if jogada else valor_medio, moeda)


def quantos_itens(nd: int, dado: Dado) -> Jogada:
    return jogar(_linha(COVIL, nd)[4], dado)


def raridade(nivel: int, valor: int) -> str:
    """`valor` é o resultado do d100."""
    limites = _linha(RARIDADE_POR_NIVEL, nivel)[1]
    return next(nome for nome, ate in zip(RARIDADES, limites, strict=True) if valor <= ate)


def tema(valor: int) -> str:
    """`valor` é o resultado do d4."""
    return TEMAS[valor - 1]
