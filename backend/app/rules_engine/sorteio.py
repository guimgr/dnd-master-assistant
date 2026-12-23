"""Jogadas e sorteios em tabelas do livro. O dado é sempre recebido, para o teste repetir."""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

# Recebe quantos lados o dado tem e devolve de 1 até esse número.
Dado = Callable[[int], int]

COLUNA_DE_DADO = re.compile(r"^(\d*)d(\d+)\*?$")
FAIXA = re.compile(r"^(\d+)(?:\s*[-–—]\s*(\d+))?$")
ABERTA = re.compile(r"^(\d+) ou (menos|mais)$")
EXPRESSAO = re.compile(r"^(\d*)d(\d+)(?:\s*([+\-−×])\s*([\d.]+))?$")
INFINITO = 10**9


@dataclass(frozen=True)
class Jogada:
    expressao: str
    dados: list[int]
    total: int


def jogar(expressao: str, dado: Dado) -> Jogada:
    """Uma jogada como o livro escreve: "2d8 × 10", "1d4 − 1"."""
    lida = EXPRESSAO.match(expressao)
    if not lida:
        raise ValueError(f"Jogada desconhecida: {expressao}")
    dados = [dado(int(lida[2])) for _ in range(int(lida[1] or 1))]
    total = sum(dados)
    if lida[3]:
        numero = int(lida[4].replace(".", ""))
        total = (
            total * numero if lida[3] == "×" else total + (numero if lida[3] == "+" else -numero)
        )
    return Jogada(expressao, dados, max(0, total))


@dataclass(frozen=True)
class Entrada:
    minimo: int
    maximo: int
    celulas: list[str]


@dataclass(frozen=True)
class Tabela:
    grupo: str
    quantos: int
    lados: int
    colunas: list[str]
    entradas: list[Entrada]

    @property
    def dado(self) -> str:
        return f"{self.quantos}d{self.lados}"

    def achar(self, valor: int) -> Entrada:
        """Um modificador pode levar além da tabela: vale a entrada da ponta."""
        valor = min(max(valor, self.entradas[0].minimo), self.entradas[-1].maximo)
        return next(item for item in self.entradas if item.minimo <= valor <= item.maximo)


def ler_faixa(texto: str, lados: int) -> tuple[int, int] | None:
    texto = texto.strip()
    if aberta := ABERTA.match(texto):
        numero = int(aberta[1])
        return (-INFINITO, numero) if aberta[2] == "menos" else (numero, INFINITO)
    if not (lida := FAIXA.match(texto)):
        return None
    # No d100, "00" é o 100.
    minimo, maximo = (int(parte) or lados for parte in (lida[1], lida[2] or lida[1]))
    return (minimo, maximo) if minimo <= maximo else None


def montar(colunas: Sequence[str], linhas: Sequence[Sequence[str]]) -> list[Tabela]:
    """Lê uma tabela de sorteio. Se faltar ou repetir algum resultado, não devolve nada.

    Aceita a tabela dividida em duas metades lado a lado e a que repete o dado para cada grupo.
    """
    posicoes = [i for i, nome in enumerate(colunas) if COLUNA_DE_DADO.match(nome.strip())]
    if not posicoes:
        return []
    dados = {colunas[i].strip(" *") for i in posicoes}
    if len(dados) != 1:
        return []
    lido = COLUNA_DE_DADO.match(dados.pop())
    quantos, lados = int(lido[1] or 1), int(lido[2])
    if posicoes[0] == 1 and len(posicoes) == 1:
        return _por_grupo(colunas, linhas, quantos, lados)
    if posicoes[0] != 0:
        return []
    fins = [*posicoes[1:], len(colunas)]
    blocos = [(inicio, fim) for inicio, fim in zip(posicoes, fins, strict=True)]
    nomes = [list(colunas[inicio + 1 : fim]) for inicio, fim in blocos]
    if any(nome != nomes[0] for nome in nomes):
        return []
    pedacos = [linha[inicio:fim] for inicio, fim in blocos for linha in linhas]
    tabela = _tabela("", quantos, lados, nomes[0], [p for p in pedacos if any(p)])
    return [tabela] if tabela else []


def _por_grupo(
    colunas: Sequence[str], linhas: Sequence[Sequence[str]], quantos: int, lados: int
) -> list[Tabela]:
    grupos: dict[str, list[Sequence[str]]] = {}
    atual = ""
    for linha in linhas:
        atual = linha[0].strip() or atual
        grupos.setdefault(atual, []).append(linha[1:])
    tabelas = [
        _tabela(nome, quantos, lados, list(colunas[2:]), itens) for nome, itens in grupos.items()
    ]
    return [item for item in tabelas if item] if all(tabelas) else []


def _tabela(
    grupo: str, quantos: int, lados: int, colunas: list[str], linhas: Sequence[Sequence[str]]
) -> Tabela | None:
    entradas = []
    for linha in linhas:
        faixa = ler_faixa(linha[0], lados)
        if faixa is None or not any(cell.strip() for cell in linha[1:]):
            return None
        entradas.append(Entrada(*faixa, list(linha[1:])))
    entradas.sort(key=lambda item: item.minimo)
    if not entradas or entradas[0].minimo > quantos or entradas[-1].maximo < quantos * lados:
        return None
    if entradas[0].minimo not in (quantos, -INFINITO):
        return None
    if entradas[-1].maximo not in (quantos * lados, INFINITO):
        return None
    if any(a.maximo + 1 != b.minimo for a, b in zip(entradas, entradas[1:], strict=False)):
        return None
    return Tabela(grupo, quantos, lados, colunas, entradas)
