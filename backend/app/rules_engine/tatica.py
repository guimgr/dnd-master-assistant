"""O que as regras mudam no turno de um combatente, com o que está registrado no combate.

Livro do Jogador: glossário de regras (p. 361-377) e Estabilizando um Personagem (p. 29).
Livro dos Monstros: Uso Limitado (p. 9), para as habilidades com recarga.
O combate não guarda posições, por isso o que depende de distância é dito no texto.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from app.rules_engine.base import Ref, phb
from app.rules_engine.batalha import INCAPACITANTES, TIPOS_DE_DANO, Batalha, Combatente

CONDICAO = "phb:condicao:"
# Páginas das condições usadas aqui, conferidas com o livro em tests/test_motor_com_livro.py.
PAGINAS = {
    "amedrontado": 361, "atordoado": 363, "caido": 364, "cego": 364, "contido": 365,
    "enfeiticado": 368, "envenenado": 368, "imobilizado": 369, "incapacitado": 369,
    "inconsciente": 369, "invisivel": 370, "paralisado": 372, "petrificado": 372,
}  # fmt: skip
# Quem tem uma destas não se move.
PARADO = ("contido", "imobilizado")
# Ataques de quem tem a condição.
ATAQUES = {
    "amedrontado": "Ataca com Desvantagem enquanto a fonte do medo estiver à vista",
    "cego": "Ataca com Desvantagem",
    "contido": "Ataca com Desvantagem",
    "enfeiticado": "Não pode atacar quem o enfeitiçou",
    "envenenado": "Ataca com Desvantagem",
    "imobilizado": "Ataca com Desvantagem quem não for o imobilizador",
    "invisivel": "Ataca com Vantagem quem não puder vê-lo",
}
# "Sopro (recarga 5–6)": nome e menor resultado que devolve o uso.
RECARGA = re.compile(r"^(.+?) \(recarga (\d)(?:[–-]\d)?\)$", re.IGNORECASE)
CRITICO = "Vantagem, e o acerto a até 1,5 m é Crítico"
# Ataques contra quem tem a condição.
CONTRA = {
    "atordoado": "Vantagem",
    "caido": "Vantagem a até 1,5 m e Desvantagem de mais longe",
    "cego": "Vantagem",
    "contido": "Vantagem",
    "inconsciente": CRITICO,
    "invisivel": "Desvantagem para quem não puder vê-lo",
    "paralisado": CRITICO,
    "petrificado": "Vantagem",
}


@dataclass(frozen=True)
class Lembrete:
    texto: str
    ref: Ref


def lembretes(batalha: Batalha, id: str) -> list[Lembrete]:
    atual = batalha.achar(id)
    if atual.morto or batalha.situacao == "encerrado":
        return []
    condicoes = _condicoes(atual)
    if atual.pv_atual == 0:
        return []
    if any(CONDICAO + nome in INCAPACITANTES for nome in condicoes):
        return [Lembrete("Não pode executar ação, Ação Bônus nem Reação.", phb(369))]
    outros = [item for item in batalha.combatentes if item.id != id and not item.morto]
    return [
        *_proprios(atual, condicoes),
        *_aliados(item for item in outros if item.lado == atual.lado),
        *_inimigos(atual, [item for item in outros if item.lado != atual.lado]),
    ]


def _proprios(atual: Combatente, condicoes: dict[str, str]) -> list[Lembrete]:
    achados = []
    parado = [condicoes[nome] for nome in PARADO if nome in condicoes]
    if "caido" in condicoes:
        saida = (
            f"não consegue se levantar enquanto estiver {parado[0]}"
            if parado
            else "levantar-se gasta metade do Deslocamento"
        )
        texto = f"{condicoes['caido']}: ataca com Desvantagem; {saida}."
        achados.append(Lembrete(texto, phb(PAGINAS["caido"])))
    for nome, efeito in ATAQUES.items():
        if nome in condicoes:
            achados.append(Lembrete(f"{condicoes[nome]}: {_minusculo(efeito)}.", _pagina(nome)))
    if atual.concentracao:
        texto = f"Começar outra magia de Concentração encerra {atual.concentracao}."
        achados.append(Lembrete(texto, phb(365)))
    if atual.pv_atual * 2 <= atual.pv_maximo and not parado:
        texto = (
            "Está com metade dos PV ou menos. Esquivar impõe Desvantagem aos ataques de quem ele "
            "puder ver, até o próximo turno dele."
        )
        achados.append(Lembrete(texto, phb(368)))
    for contador in atual.contadores:
        recarga = RECARGA.match(contador.nome)
        if recarga and contador.gasto:
            menor = int(recarga[2])
            valores = "6" if menor == 6 else f"{menor} a 6"
            texto = f"{recarga[1]}: jogue 1d6 no início do turno. Com {valores}, volta a ter o uso."
            achados.append(Lembrete(texto, Ref("mm", 9)))
    return achados


def _aliados(aliados: Iterable[Combatente]) -> list[Lembrete]:
    return [
        Lembrete(
            f"{item.nome} está morrendo ({item.falhas_morte} de 3 falhas). Ajudar, com Sabedoria "
            "(Medicina) CD 10, estabiliza.",
            phb(29),
        )
        for item in aliados
        if item.pv_atual == 0 and item.sucessos_morte < 3
    ]


def _inimigos(atual: Combatente, inimigos: list[Combatente]) -> list[Lembrete]:
    causa = [
        tipo
        for tipo in TIPOS_DE_DANO
        if any(re.search(rf"\b{tipo}\b", acao.texto, re.IGNORECASE) for acao in atual.acoes)
    ]
    achados = []
    for item in inimigos:
        condicoes = _condicoes(item)
        for nome, efeito in CONTRA.items():
            if nome in condicoes:
                texto = f"Atacar {item.nome} ({condicoes[nome]}): {efeito}."
                achados.append(Lembrete(texto, _pagina(nome)))
        if item.concentracao:
            texto = (
                f"Causar dano a {item.nome} pode encerrar {item.concentracao}: ele faz uma "
                "salvaguarda de Constituição."
            )
            achados.append(Lembrete(texto, phb(365)))
        for defesas, efeito, pagina in (
            (item.vulnerabilidades, "sofre o dobro do dano", 377),
            (item.resistencias, "sofre metade do dano", 374),
            (item.imunidades, "não sofre dano", 369),
        ):
            tipos = [tipo for tipo in causa if tipo in defesas]
            if tipos:
                achados.append(Lembrete(f"{item.nome} {efeito} {_lista(tipos)}.", phb(pagina)))
    return _sem_repetir(achados)


def _condicoes(item: Combatente) -> dict[str, str]:
    """Parte final da chave e o nome, só das condições do livro."""
    return {
        efeito.chave.removeprefix(CONDICAO): efeito.nome
        for efeito in item.efeitos
        if efeito.chave and efeito.chave.startswith(CONDICAO)
    }


def _pagina(condicao: str) -> Ref:
    return phb(PAGINAS[condicao])


def _minusculo(texto: str) -> str:
    return texto[0].lower() + texto[1:]


def _lista(partes: list[str]) -> str:
    return " e ".join(filter(None, [", ".join(partes[:-1]), partes[-1]]))


def _sem_repetir(achados: list[Lembrete]) -> list[Lembrete]:
    return list(dict.fromkeys(achados))
