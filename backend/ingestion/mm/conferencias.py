"""Divergências do Livro dos Monstros resolvidas olhando a página. As páginas são as impressas.

Quando o próprio livro mostra qual é o número certo, o registro usa esse número. Quando não mostra,
vale o que está impresso.
"""

from ingestion.conferencia import Decision

PRINTED = "Está assim no livro, e nada nele diz outro número. Vale o impresso."


def _creature(name: str, field: str, read: str, reason: str, **changes: object) -> Decision:
    return Decision(
        f"mm:criatura:{name}", field, read, reason,
        {path.replace("__", "/"): value for path, value in changes.items()},
    )  # fmt: skip


DECISIONS: list[Decision] = [
    _creature("arquimago", "xp", "8000",
        "A ficha diz XP 8.000 (p. 231), mas o ND 12 vale 8.400 na tabela Pontos de Experiência "
        "por Nível de Desafio (p. 8) e nas outras fichas de ND 12. Vale 8.400.",
        xp=8400),
    _creature("arquimago", "iniciativa", "+7 (17)",
        f"Destreza +2 com o Bônus de Proficiência +4 daria +6 ou +10 (p. 7). {PRINTED}"),
    _creature("banshee", "pontos_vida", "54 (12d8)",
        "A descrição não traz o tamanho (p. 29). O Dado de Vida d8 é o das criaturas Médias "
        "(p. 7)."),
    _creature("dragao-vermelho-filhote", "acoes/1/texto", "9 (1d6)",
        "O livro diz 9 (1d6) de dano ígneo (p. 126), mas a média de 1d6 é 3 (p. 10). Valem os "
        "dados: 3 (1d6).",
        acoes__1__texto=("9 (1d6)", "3 (1d6)")),
    _creature("enxame-de-lemures", "acoes/3/texto", "2 (2d8 + 2)",
        "O livro diz 2 (2d8 + 2) de dano venenoso (p. 220), mas a média é 11 (p. 10). Com menos "
        "dados, o enxame ensanguentado já causa 9. Vale 11 (2d8 + 2).",
        acoes__3__texto=("2 (2d8 + 2)", "11 (2d8 + 2)")),
    _creature("espreitador-invisivel", "iniciativa", "+7 (22)",
        "O livro diz +7 (22) (p. 151). Nas outras fichas, o valor entre parênteses é "
        "10 mais o bônus. Vale +7 (17).",
        iniciativa="+7 (17)"),
    _creature("monte-verderrante", "detalhes/Perícias", "Furtividade +3",
        f"Destreza -1 com o Bônus de Proficiência +3 daria +2 ou +5. {PRINTED}"),
    _creature("mumia-real", "detalhes/Perícias", "Religião +9",
        "O livro diz Religião +9 e Percepção +5 (p. 259), mas a Percepção passiva da ficha é 19. "
        "Os dois números estão trocados: Percepção +9 e Religião +5.",
        detalhes__Perícias="História +5, Percepção +9, Religião +5"),
    _creature("mumia-real", "detalhes/Perícias", "Percepção +5",
        "Trocada com Religião. Veja a nota acima."),
    _creature("mumia-real", "detalhes/Sentidos", "Percepção passiva 19",
        "Certa com Percepção +9."),
    _creature("ra-gigante", "detalhes/Perícias", "Furtividade +4",
        f"Destreza +1 com o Bônus de Proficiência +2 daria +3 ou +5. {PRINTED}"),
    _creature("thri-kreen-psionte", "iniciativa", "+6 (16)",
        f"Destreza +2 com o Bônus de Proficiência +3 daria +5 ou +8. {PRINTED}"),
]  # fmt: skip
