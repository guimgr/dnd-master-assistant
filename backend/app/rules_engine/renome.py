"""Renome, regra opcional. Livro do Mestre, p. 101."""

from dataclasses import dataclass

from app.rules_engine.base import Ref

REF = Ref("dmg", 101)

# O livro diz "pode trazer": o mestre decide o que vale em cada grupo.
BENEFICIOS = (
    (3, "Membro respeitado: os outros são amigáveis e dão alojamento e comida em dificuldade."),
    (3, "Pode ter um contato confiável, um esconderijo ou desconto em equipamento de aventura."),
    (10, "Pode ter acesso a poções e pergaminhos, pedir um favor ou apoio em missões perigosas."),
    (
        50,
        "Pode convocar um pequeno exército, adquirir um item mágico raro, ter ajuda de um "
        "conjurador ou dar missões a membros de status inferior.",
    ),
)


@dataclass(frozen=True)
class Renome:
    valor: int
    beneficios: list[str]
    ref: Ref = REF


def avaliar(valor: int) -> Renome:
    if valor < 0:
        raise ValueError("O renome nunca fica abaixo de 0")
    return Renome(valor, [texto for minimo, texto in BENEFICIOS if valor >= minimo])
