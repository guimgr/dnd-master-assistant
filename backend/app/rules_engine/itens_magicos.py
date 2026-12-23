"""Itens mágicos do inventário que mudam números da ficha.

Livro do Jogador, p. 232-233: um item que pede sintonização só funciona sintonizado, e um item de
vestir só funciona vestido.
"""

import re
from collections import Counter

from app.rules_engine.catalogo import Registro
from app.rules_engine.montagem import Montagem
from app.rules_engine.tipos import Item

LIMITE_DE_SINTONIZACAO = 3
# Alvo e valor. Cada item tem a descrição no Livro do Mestre, na página do registro.
BONUS = {
    "anel-de-protecao": {"ca": 1, "salvaguardas": 1},
    "manto-de-protecao": {"ca": 1, "salvaguardas": 1},
    "braceletes-de-defesa": {"ca_sem_armadura": 2},
    # "Testes de atributo" cobre as perícias e a Iniciativa.
    "pedra-da-boa-sorte-pedra-da-sorte": {"pericias": 1, "iniciativa": 1, "salvaguardas": 1},
    "tunica-das-estrelas": {"salvaguardas": 1},
}
BONUS_POR_VERSAO = {("pedra-de-ioun", "Proteção"): {"ca": 1}}
VALOR_DE_ATRIBUTO = {
    "amuleto-da-saude": ("Constituição", 19),
    "manoplas-do-poder-de-ogro": ("Força", 19),
    "tiara-do-intelecto": ("Inteligência", 19),
}
CINTURAO = "cinturao-da-forca-de-gigante"


def abrir_magico(m: Montagem, item: Item) -> Registro | None:
    return m.catalogo.abrir(item.chave, "item_magico")


def funcionando(item: Item, registro: Registro) -> bool:
    return item.quantidade > 0 and (item.sintonizado or not registro.dados["sintonizacao"])


def aplicar_itens(m: Montagem) -> None:
    aplicados = set()
    for item in m.ficha.inventario:
        registro = abrir_magico(m, item)
        # Dois exemplares iguais não somam.
        if registro is None or registro.chave in aplicados or not item.equipado:
            continue
        if not funcionando(item, registro):
            continue
        sufixo = registro.chave.rsplit(":", 1)[1]
        bonus = BONUS.get(sufixo) or BONUS_POR_VERSAO.get((sufixo, item.variante)) or {}
        for alvo, valor in bonus.items():
            m.somar_em(alvo, item.nome, valor, registro.ref)
        if (atributo := _atributo(registro, sufixo, item.variante)) and (
            falta := atributo[1] - m.valor(atributo[0])
        ) > 0:
            m.aumentar(atributo[0], falta, atributo[1], item.nome, registro.ref)
        if bonus or atributo:
            aplicados.add(registro.chave)


def _atributo(registro: Registro, sufixo: str, variante: str) -> tuple[str, int] | None:
    if sufixo != CINTURAO:
        return VALOR_DE_ATRIBUTO.get(sufixo)
    for linhas in registro.tabelas.values():
        for nome, valor, *_ in linhas:
            if nome == variante and re.fullmatch(r"\d+", valor):
                return "Força", int(valor)
    return None


def conferir_sintonia(m: Montagem) -> list[str]:
    """p. 232: até três itens, e só um exemplar de cada."""
    sintonizados = [item for item in m.ficha.inventario if item.sintonizado]
    # p. 143: o Ladrão de nível 13 chega a quatro.
    ladrao = any(item.nome == "Usar Dispositivo Mágico" for item in m.caracteristicas)
    limite = LIMITE_DE_SINTONIZACAO + ladrao
    avisos = []
    if len(sintonizados) > limite:
        avisos.append(
            f"Sintonizado com {len(sintonizados)} itens. O limite é {limite} (p. 232)."
        )
    for chave, vezes in Counter(item.chave for item in sintonizados if item.chave).items():
        if vezes > 1:
            avisos.append(
                f"Só é possível se sintonizar com um exemplar de {m.catalogo.nome(chave)} (p. 232)."
            )
    return avisos
