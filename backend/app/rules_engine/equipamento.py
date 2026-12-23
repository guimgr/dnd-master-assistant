"""Equipamento inicial e peso. Livro do Jogador, capítulos 3, 4 e 6."""

import re
from dataclasses import dataclass

from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.loja import lote, ofertar
from app.rules_engine.montagem import Montagem
from app.rules_engine.tipos import Item, Opcao

LETRA = re.compile(r"\(([A-C])\) ")
DINHEIRO = re.compile(r"^([\d.]+) PO$")
# Como o texto do equipamento inicial chama itens que têm outro nome na tabela do capítulo 6.
NOMES_NA_TABELA = {
    "Armadura de Couro": "Couro",
    "Armadura de Couro Batido": "Couro Batido",
    "Roupas de Viagem": "Roupas, Viagem",
    "Roupas Finas": "Roupas, Finas",
    "Balde de Ferro": "Balde",
    "Kit de Jogo": "Kit de Jogos",
}
FOCOS = {
    "cajado": "Cajado (também um Bastão)",
    "cristal": "Cristal",
    "orbe": "Orbe",
    "ramo de visco": "Ramo de visco",
}


@dataclass(frozen=True)
class ItemInicial:
    nome: str
    chave: str | None
    quantidade: int


@dataclass(frozen=True)
class Pacote:
    itens: list[ItemInicial]
    moedas_po: int


def separar_pacotes(texto: str) -> dict[str, str]:
    """Texto de cada letra. O livro esquece o "(A)" no Clérigo."""
    corpo = texto.split(": ", 1)[1]
    if not corpo.startswith("(A)"):
        corpo = f"(A) {corpo}"
    partes = LETRA.split(corpo)[1:]
    return {
        letra: re.sub(r"[;.,]?( ou)?\s*$", "", conteudo)
        for letra, conteudo in zip(partes[::2], partes[1::2], strict=True)
    }


def opcoes_de_pacote(texto: str) -> list[Opcao]:
    return [Opcao(letra, letra, detalhe=item) for letra, item in separar_pacotes(texto).items()]


def ler_pacote(texto: str, catalogo: Catalogo, ferramenta: str | None) -> Pacote:
    """Itens de um pacote. O que não está na tabela do livro entra como item escrito à mão."""
    itens: list[ItemInicial] = []
    moedas = 0
    for parte in re.split(r", (?![^(]*\))| e (?=\d+ PO$)", texto):
        nome = parte.strip()
        if dinheiro := DINHEIRO.match(nome):
            moedas += int(dinheiro[1].replace(".", ""))
            continue
        quantidade = 1
        if numero := re.match(r"(\d+) (.+)", nome):
            quantidade, nome = int(numero[1]), numero[2]
        itens.append(_achar_item(nome, quantidade, catalogo, ferramenta))
    return Pacote(itens, moedas)


def _achar_item(nome: str, quantidade: int, catalogo: Catalogo, ferramenta: str | None):
    nome = nome[0].upper() + nome[1:]
    base, _, detalhe = nome.partition(" (")
    detalhe = detalhe.rstrip(")")
    if base.startswith(("Ferramentas de Artesão", "Instrumento Musical", "Kit de Jogo")):
        if ferramenta:
            registro = catalogo.por_nome("equipamento", ferramenta)
            return ItemInicial(ferramenta, registro.chave if registro else None, quantidade)
        base = base.split(" à sua escolha")[0].split(" ou ")[0]
    if base.startswith("Foco") and detalhe.lower() in FOCOS:
        druidico = "Druídico" in base and detalhe.lower() == "cajado"
        nome_foco = "Cajado de madeira (também um Bastão)" if druidico else FOCOS[detalhe.lower()]
        registro = catalogo.por_nome("equipamento", nome_foco)
        return ItemInicial(nome, registro.chave if registro else None, quantidade)
    if porcoes := re.match(r"(\d+) (?:folhas|frascos)$", detalhe):
        quantidade, detalhe = int(porcoes[1]), ""
    procurado = NOMES_NA_TABELA.get(base, base)
    registro = catalogo.por_nome("equipamento", procurado)
    titulo = registro.nome if registro else base
    if detalhe:
        titulo = f"{titulo} ({detalhe})"
    return ItemInicial(titulo, registro.chave if registro else None, quantidade)


def pacote_inicial(m: Montagem) -> Pacote:
    """Equipamento da classe e do antecedente, conforme as opções escolhidas."""
    itens: list[ItemInicial] = []
    moedas = 0
    for origem, id, campo in (
        (m.classe, "classe", "equipamento_inicial"),
        (m.antecedente, "antecedente", "equipamento"),
    ):
        if origem is None:
            continue
        letra = next(iter(m.ficha.escolhas.get(f"{id}.equipamento", [])), None)
        texto = separar_pacotes(origem.dados[campo]).get(letra or "")
        if texto is None:
            continue
        escolhida = "classe.ferramentas" if id == "classe" else "antecedente.ferramenta"
        ferramenta = next(iter(m.ficha.escolhas.get(escolhida, [])), None)
        pacote = ler_pacote(texto, m.catalogo, ferramenta)
        itens += pacote.itens
        moedas += pacote.moedas_po
    return Pacote(itens, moedas)


def peso_do_item(item: Item, catalogo: Catalogo) -> float:
    """Peso de uma unidade. O item mágico pesa como o item comum em que foi feito."""
    registro = catalogo.abrir(item.chave, "equipamento") or catalogo.abrir(item.base, "equipamento")
    return peso_kg(registro, item.variante)


def peso_kg(registro: Registro | None, variante: str = "") -> float:
    """ "Varia" e "—" contam como zero."""
    if registro is None:
        return 0
    texto = registro.dados["peso"] or ""
    if variante and (oferta := ofertar(registro, None)):
        texto = next((v.peso or "" for v in oferta.variantes if v.nome == variante), texto)
    medida = re.match(r"([\d.,]+) (k?g)\b", texto)
    if medida is None:
        return 0
    valor = float(medida[1].replace(".", "").replace(",", "."))
    if medida[2] == "g":
        valor /= 1000
    # A munição tem o peso do conjunto.
    return valor / lote(registro)
