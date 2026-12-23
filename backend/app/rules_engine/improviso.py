"""Números para decidir na hora. Livro do Mestre, p. 29 a 31."""

from app.rules_engine.base import Ref

REF_CD = Ref("dmg", 29)
REF_DANO = Ref("dmg", 31)

CDS = (
    ("Muito fácil", 5), ("Fácil", 10), ("Média", 15),
    ("Difícil", 20), ("Muito difícil", 25), ("Quase impossível", 30),
)  # fmt: skip
# Nível mínimo e máximo, dano superficial e dano mortal.
GRAVIDADE = (
    (1, 4, "1d10", "2d10"),
    (5, 10, "2d10", "4d10"),
    (11, 16, "4d10", "10d10"),
    (17, 20, "10d10", "18d10"),
)
