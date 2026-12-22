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


# p. 45: espaços de cada círculo, do nível 1 ao 20 de conjurador multiclasse.
ESPACOS_MULTICLASSE = (
    (2,), (3,), (4, 2), (4, 3), (4, 3, 2), (4, 3, 3), (4, 3, 3, 1), (4, 3, 3, 2), (4, 3, 3, 3, 1),
    (4, 3, 3, 3, 2), (4, 3, 3, 3, 2, 1), (4, 3, 3, 3, 2, 1), (4, 3, 3, 3, 2, 1, 1),
    (4, 3, 3, 3, 2, 1, 1), (4, 3, 3, 3, 2, 1, 1, 1), (4, 3, 3, 3, 2, 1, 1, 1),
    (4, 3, 3, 3, 2, 1, 1, 1, 1), (4, 3, 3, 3, 3, 1, 1, 1, 1), (4, 3, 3, 3, 3, 2, 1, 1, 1),
    (4, 3, 3, 3, 3, 2, 2, 1, 1),
)  # fmt: skip
CONJURADORES_PLENOS = {"Bardo", "Clérigo", "Druida", "Feiticeiro", "Mago"}
MEIO_CONJURADORES = {"Guardião", "Paladino"}


@dataclass(frozen=True)
class GanhosMulticlasse:
    """O que se ganha ao entrar em uma classe depois do nível 1."""

    pagina: int
    armas: tuple[str, ...] = ()
    armaduras: tuple[str, ...] = ()
    ferramentas: tuple[str, ...] = ()
    pericias: int = 0
    instrumentos: int = 0


# Seção "Como um Personagem Multiclasse" de cada classe.
GANHOS_MULTICLASSE = {
    "Bárbaro": GanhosMulticlasse(51, ("Armas Marciais",), ("Escudo",)),
    "Bardo": GanhosMulticlasse(59, armaduras=("Leve",), pericias=1, instrumentos=1),
    "Bruxo": GanhosMulticlasse(69, armaduras=("Leve",)),
    "Clérigo": GanhosMulticlasse(81, armaduras=("Leve", "Média", "Escudo")),
    "Druida": GanhosMulticlasse(91, armaduras=("Leve", "Escudo")),
    "Feiticeiro": GanhosMulticlasse(103),
    "Guardião": GanhosMulticlasse(
        117, ("Armas Marciais",), ("Leve", "Média", "Escudo"), pericias=1
    ),
    "Guerreiro": GanhosMulticlasse(127, ("Armas Marciais",), ("Leve", "Média", "Escudo")),
    "Ladino": GanhosMulticlasse(
        137, armaduras=("Leve",), ferramentas=("Ferramentas de Ladrão",), pericias=1
    ),
    "Mago": GanhosMulticlasse(147),
    "Monge": GanhosMulticlasse(159),
    "Paladino": GanhosMulticlasse(167, ("Armas Marciais",), ("Leve", "Média", "Escudo")),
}


def modificador(valor: int) -> int:
    """p. 10"""
    return (valor - 10) // 2


def bonus_proficiencia(nivel: int) -> int:
    """p. 13"""
    return 2 + (nivel - 1) // 4
