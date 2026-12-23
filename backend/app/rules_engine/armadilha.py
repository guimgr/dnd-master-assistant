"""Criar armadilhas. Livro do Mestre, p. 52 e 55."""

from dataclasses import dataclass

from app.rules_engine.base import Ref

REF_CONSTRUIR = Ref("dmg", 55)
INCOMODA, MORTAL = "incômoda", "mortal"


@dataclass(frozen=True)
class Medida:
    nivel_minimo: int
    nivel_maximo: int
    gravidade: str
    ataque: int
    cd_minima: int
    cd_maxima: int
    dano: str
    media: int


CONSTRUIR = [
    Medida(1, 4, INCOMODA, 4, 10, 12, "1d10", 5),
    Medida(5, 10, INCOMODA, 4, 12, 14, "2d10", 11),
    Medida(11, 16, INCOMODA, 4, 14, 16, "4d10", 22),
    Medida(17, 20, INCOMODA, 4, 16, 18, "10d10", 55),
    Medida(1, 4, MORTAL, 8, 13, 15, "2d10", 11),
    Medida(5, 10, MORTAL, 8, 15, 17, "4d10", 22),
    Medida(11, 16, MORTAL, 8, 17, 19, "10d10", 55),
    Medida(17, 20, MORTAL, 8, 19, 21, "18d10", 99),
]
