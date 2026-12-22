"""Divergências do Livro do Jogador já resolvidas. As páginas são as impressas.

O próprio livro esclarece quase todas. Nas últimas cinco ele diz as duas coisas, e a escolha é de
Gab (22/12/2026).
"""

from ingestion.conferencia import Decision

MARKERS = (
    "Vale o texto da magia. Na lista, C quer dizer Concentração, R quer dizer Ritual e M quer "
    "dizer componente Material específico (p. 62)."
)
MODIFIER = "O modificador vem do valor do atributo (tabela Modificadores de Atributo, p. 10)."


def _school(name: str, read: str, listed: str) -> Decision:
    reason = f"O livro diz as duas coisas: {read} no texto e {listed}. Gab decidiu usar o texto."
    return Decision(f"phb:magia:{name}", "escola", read, reason)


def _feature(name: str, level: int, read: str, reason: str) -> Decision:
    return Decision(f"phb:classe:{name}", f"progressao.caracteristica.{level}", read, reason)


def _markers(name: str, read: str, reason: str, **changes: object) -> Decision:
    return Decision(f"phb:magia:{name}", "marcadores", read, f"{reason} {MARKERS}", changes)


def _modifier(name: str, attribute: str, read: str, value: int, reason: str) -> Decision:
    return Decision(
        f"phb:criatura:{name}", f"atributos.{attribute}", read, f"{reason} {MODIFIER}",
        {f"atributos/{attribute}/{part}": value for part in ("modificador", "salvaguarda")},
    )  # fmt: skip


DECISIONS = [
    _feature("bardo", 9, "Especialização",
        "A Especialização do nível 9 está na característica Especialista, do nível 2: no nível 9 "
        "o Bardo a recebe em mais duas perícias (p. 60)."),
    _feature("clerigo", 14, "Golpes Abençoados Aprimorado",
        "É a característica Golpes Abençoados Aprimorados, descrita na p. 83 e no índice."),
    _feature("feiticeiro", 2, "Opções de Metamagia",
        "Não é outra característica: é a lista de opções que Metamagia manda consultar (p. 105)."),
    _feature("ladino", 1, "Especialização",
        "A característica se chama Especialista no texto (p. 137) e no índice."),
    _feature("ladino", 1, "Gíria dos Ladrões",
        "A característica se chama Gíria do Ladrão (p. 137). Gíria dos Ladrões é o idioma que ela "
        "ensina (p. 37)."),
    _feature("monge", 6, "Ataques Potencializados",
        "A característica se chama Golpes Potencializados no texto (p. 161) e no índice."),
    _feature("monge", 10, "Autocura",
        "A característica se chama Restauro Pessoal no texto (p. 161) e no índice."),
    Decision("phb:talento:tocado-pelas-sombras", "categoria", "Geral",
        "A Lista de Talentos chama este talento de Tocado pela Sombra (p. 200). O texto (p. 208) e "
        "o índice usam Tocado Pelas Sombras. As duas partes dizem que ele é Geral."),
    Decision("phb:talento:tocado-por-fadas", "categoria", "Geral",
        "A Lista de Talentos (p. 200) e o índice chamam este talento de Tocado pelas Fadas. As "
        "duas partes dizem que ele é Geral."),
    Decision("phb:equipamento:dardo", "texto",
        "1d4 Perfurante / Acuidade, Arremesso (Alcance 6/18),",
        "A vírgula no fim das propriedades é erro de impressão da tabela (p. 215)."),
    Decision("phb:equipamento:espada-curta", "texto", "1d6 Perfurante, / Acuidade, Leve",
        "A vírgula depois do dano é erro de impressão da tabela (p. 215)."),
    Decision("phb:magia:fome-de-hadar", "escola", "Invocação",
        "A lista do Bruxo diz Conjuração (p. 74), mas não existe escola com esse nome. A tabela "
        "Escolas de Magia traz Invocação (p. 236), como no texto."),
    Decision("phb:magia:remeter", "escola", "Adivinhação",
        "Só a lista do Clérigo diz Evocação (p. 84). O texto e as listas do Bardo (p. 63) e do "
        "Mago (p. 151) dizem Adivinhação."),
    Decision("phb:magia:tempestade-radiante-de-jallarzi", "classes", "Bruxo, Mago",
        "A lista do Mago escreve o nome como Jallazar (p. 152). É a mesma magia: o texto a dá ao "
        "Bruxo e ao Mago."),
    _markers("criacao", "—", "A duração é Especial, sem Concentração."),
    _markers("golpe-certeiro", "M", "Exige uma arma com valor mínimo."),
    _markers("invisibilidade", "C", "O material não tem preço nem é consumido."),
    _markers("invocar-barragem", "M", "Exige uma arma com valor mínimo."),
    _markers("invocar-saraivada", "M", "Exige uma arma com valor mínimo."),
    _markers("mover-terra", "C", "A duração exige Concentração."),
    _markers("piscar", "—", "A duração é de 1 minuto, sem Concentração."),
    _markers("praga-de-insetos", "C", "O material não tem preço nem é consumido."),
    _markers("projecao-astral", "M",
        "Exige materiais com preço, e a duração não tem Concentração."),
    _markers("repouso-tranquilo", "R",
        "O material são 2 Peças de Cobre, que a magia consome.", material_custo_pc=2),
    _markers("sugestao-em-massa", "—", "A duração é de 24 horas, sem Concentração."),
    _modifier("inseto-gigante", "Sabedoria", "-3", -4,
        "A ficha imprime −3 (p. 290), mas Sabedoria 3 dá −4."),
    _modifier("espirito-infero", "Constituição", "+2", 3,
        "A ficha imprime +2 (p. 295), mas Constituição 16 dá +3."),
    _modifier("cabra", "Inteligência", "-5", -4,
        "A ficha imprime −5 (p. 347), mas Inteligência 2 dá −4, como no Livro dos Monstros "
        "(p. 351)."),
    Decision("phb:criatura:tigre", "pontos_vida", "30 (4d10 + 6)",
        "A fórmula impressa (p. 358) dá 28. Quatro dados com Constituição +2 somam 8, e "
        "30 (4d10 + 8) é também o que está no Livro dos Monstros (p. 371).",
        {"pontos_vida": "30 (4d10 + 8)"}),
    _school("consagrar", "Abjuração", "Evocação na lista do Clérigo (p. 84)"),
    _school(
        "esfera-flamejante", "Invocação",
        "Evocação nas listas do Druida, do Feiticeiro e do Mago (p. 95, 107 e 150)"),
    _school("favor-divino", "Transmutação", "Evocação na lista do Paladino (p. 170)"),
    _school("manto-do-cruzado", "Evocação", "Transmutação na lista do Paladino (p. 170)"),
    Decision("phb:equipamento:saca", "custo", "1 PP",
        "O livro diz as duas coisas: 1 PP no texto (p. 228) e 1 PC na tabela (p. 222). Gab decidiu "
        "usar a tabela.",
        {"custo": "1 PC", "custo_pc": 1}),
]  # fmt: skip
