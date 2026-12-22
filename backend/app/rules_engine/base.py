"""Peças comuns do motor: referências, somas com origem e tabelas pequenas do Livro do Jogador.

As tabelas deste arquivo são conferidas com o livro em tests/test_motor_com_livro.py.
"""

import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Ref:
    livro: str
    pagina: int


def phb(pagina: int) -> Ref:
    return Ref("phb", pagina)


@dataclass(frozen=True)
class Parcela:
    """Um pedaço de um número da ficha. Sem referência quando não vem de um livro."""

    nome: str
    valor: float
    ref: Ref | None = None


@dataclass(frozen=True)
class Resultado:
    valor: float
    parcelas: list[Parcela]


def somar(parcelas: list[Parcela]) -> Resultado:
    """A primeira parcela fica mesmo que seja zero. As outras só aparecem se mudarem o total."""
    visiveis = parcelas[:1] + [item for item in parcelas[1:] if item.valor]
    return Resultado(sum(item.valor for item in visiveis), visiveis)


def normalizar(nome: str) -> str:
    texto = unicodedata.normalize("NFKD", nome.lower())
    return " ".join("".join(c for c in texto if not unicodedata.combining(c)).split())


ATRIBUTOS = ("Força", "Destreza", "Constituição", "Inteligência", "Sabedoria", "Carisma")
ATRIBUTOS_MENTAIS = ("Inteligência", "Sabedoria", "Carisma")

# p. 13
PERICIAS = {
    "Acrobacia": "Destreza",
    "Arcanismo": "Inteligência",
    "Atletismo": "Força",
    "Atuação": "Carisma",
    "Enganação": "Carisma",
    "Furtividade": "Destreza",
    "História": "Inteligência",
    "Intimidação": "Carisma",
    "Intuição": "Sabedoria",
    "Investigação": "Inteligência",
    "Lidar com Animais": "Sabedoria",
    "Medicina": "Sabedoria",
    "Natureza": "Inteligência",
    "Percepção": "Sabedoria",
    "Persuasão": "Carisma",
    "Prestidigitação": "Destreza",
    "Religião": "Inteligência",
    "Sobrevivência": "Sabedoria",
}

# p. 37
IDIOMAS_COMUNS = (
    "Anão", "Dracônico", "Élfico", "Gigante", "Gnômico", "Goblin", "Língua de Sinais Comum",
    "Orc", "Pequenino",
)  # fmt: skip
IDIOMAS_RAROS = (
    "Abissal", "Celestial", "Dialeto Obscuro", "Druídico", "Gíria dos Ladrões", "Infernal",
    "Primordial", "Silvestre", "Subcomum",
)  # fmt: skip

# p. 38
CONJUNTO_PADRAO = (15, 14, 13, 12, 10, 8)
PONTOS_DISPONIVEIS = 27
CUSTO_PONTOS = {8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 7, 15: 9}
CONJUNTO_POR_CLASSE = {
    "Bárbaro": (15, 13, 14, 10, 12, 8),
    "Bardo": (8, 14, 12, 13, 10, 15),
    "Bruxo": (8, 14, 13, 12, 10, 15),
    "Clérigo": (14, 8, 13, 10, 15, 12),
    "Druida": (8, 12, 14, 13, 15, 10),
    "Feiticeiro": (10, 13, 14, 8, 12, 15),
    "Guardião": (12, 15, 13, 8, 14, 10),
    "Guerreiro": (15, 14, 13, 8, 10, 12),
    "Ladino": (12, 15, 13, 14, 10, 8),
    "Mago": (8, 12, 13, 15, 14, 10),
    "Monge": (12, 15, 13, 10, 14, 8),
    "Paladino": (15, 10, 13, 8, 12, 14),
}

# p. 41: XP mínimo de cada nível, a partir do nível 1.
XP_POR_NIVEL = (
    0, 300, 900, 2_700, 6_500, 14_000, 23_000, 34_000, 48_000, 64_000, 85_000, 100_000, 120_000,
    140_000, 165_000, 195_000, 225_000, 265_000, 305_000, 355_000,
)  # fmt: skip


def modificador(valor: int) -> int:
    """p. 10"""
    return (valor - 10) // 2


def bonus_proficiencia(nivel: int) -> int:
    """p. 13"""
    return 2 + (nivel - 1) // 4
