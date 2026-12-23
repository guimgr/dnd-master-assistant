"""Lealdade de um PNJ que anda com o grupo, regra opcional. Livro do Mestre, p. 97."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.rules_engine.base import Ref

REF = Ref("dmg", 97)


@dataclass(frozen=True)
class Lealdade:
    valor: int
    maximo: int
    significado: str
    ref: Ref = REF


def maximo(carismas: Sequence[int]) -> int:
    """O maior Carisma do grupo. A escala do livro vai de 0 a 20."""
    return min(20, max(carismas, default=0))


def inicial(limite: int) -> int:
    return limite // 2


def avaliar(valor: int, limite: int) -> Lealdade:
    # O máximo muda quando o maior Carisma do grupo muda.
    valor = min(max(valor, 0), limite)
    if valor == 0:
        texto = "Não age mais pelo grupo: vai embora ou trabalha em segredo contra ele."
    elif valor < 10:
        texto = "Tenuemente fiel ao grupo."
    else:
        texto = "Arrisca qualquer coisa para ajudar os companheiros."
    return Lealdade(valor, limite, texto)
