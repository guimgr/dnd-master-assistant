"""O que a loja vende e por quanto.

Equipamento: preço das tabelas do Livro do Jogador, cap. 6. Item mágico: valor pela raridade,
Livro do Mestre, p. 217.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from app.rules_engine.base import Ref, normalizar
from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.tipos import Item

CATEGORIAS = ("equipamento", "item_magico", "veneno")
DEPARTAMENTOS = (
    "Armas", "Armaduras", "Aventura", "Ferramentas", "Montarias e veículos", "Esotéricos",
    "Poções", "Venenos", "Armas mágicas", "Armaduras mágicas", "Anéis", "Itens maravilhosos",
    "Pólvora e armas de fogo",
)  # fmt: skip

# Livro do Mestre, p. 217, em Peças de Ouro. O artefato é "Inestimável".
VALOR_POR_RARIDADE = {
    "Comum": 100,
    "Incomum": 400,
    "Raro": 4_000,
    "Muito raro": 40_000,
    "Lendário": 200_000,
}
# Livro do Jogador, p. 233: custo de escrever o pergaminho de cada círculo, em Peças de Ouro.
CUSTO_DE_ESCREVER = (15, 25, 100, 150, 1_000, 1_500, 10_000, 12_500, 15_000, 50_000)

PERGAMINHO_DE_MAGIA = "dmg:item_magico:pergaminho-de-magia"
MUNICAO_COM_BONUS = "dmg:item_magico:municao-1-2-ou-3"
# Interpretação: o Livro do Mestre só chama de consumíveis as poções e os pergaminhos (p. 216).
# Aqui estão os itens cuja descrição diz que eles acabam ao ser usados (p. 220).
CONSUMIVEIS = {
    f"dmg:item_magico:{sufixo}"
    for sufixo in (
        "bala-do-refresco", "bala-do-sustento", "bolsa-de-feijoes", "cola-suprema",
        "colar-de-bolas-de-fogo", "contas-energeticas", "gema-elemental",
        "insignia-de-pena-de-quaal", "manual-dos-golens", "municao-1-2-ou-3",
        "municao-matadora", "perfume-encantador", "pigmentos-maravilhosos-de-nolzur",
        "po-da-seca", "po-do-desaparecimento", "po-do-espirro-engasgo", "solvente-universal",
        "unguento-de-keoghtom", "vela-de-invocacao",
    )
}  # fmt: skip

DEPARTAMENTO_POR_CATEGORIA = {
    "Arma": "Armas mágicas",
    "Armadura": "Armaduras mágicas",
    "Anel": "Anéis",
    "Poção": "Poções",
    "Item maravilhoso": "Itens maravilhosos",
}
# Como o Livro do Mestre chama itens que têm outro nome no Livro do Jogador.
NOMES_DE_BASE = {
    "bastao": "Cajado",
    "longo": "Arco Longo",
    "armadura de placas": "Placas",
    "de placas": "Placas",
    "de placas parcial": "Placas Parcial",
    "lorica de escamas": "Loriga de Escamas",
}
NOME_COM_BONUS = re.compile(r" \+1, \+2 ou \+3$")
RARIDADE = r"(?:muito rar[oa]|incomum|comum|rar[oa]|lendári[oa])"
RARIDADE_COM_NOME = re.compile(rf"({RARIDADE}) \(([^)]+)\)", re.I)
TITULO_COM_RARIDADE = re.compile(rf"\*\*\*([^*(]+?) \(({RARIDADE})\)", re.I)
VARIANTE_COM_PRECO = re.compile(r"([^,(]+?) \(([\d.]+) (PO|PP|PC)(?:, ([\d.,]+ k?g))?\)")
FAIXA_DE_DADO = re.compile(r"\d\d-\d\d$")
BONUS_DE_ARMA = re.compile(
    r"bônus de \+(\d) (?:nas|às) jogadas de ataque e (?:jogadas )?(?:de )?dano feitas com"
)
BONUS_DE_ARMADURA = re.compile(r"bônus de \+(\d) na classe de armadura(?! contra)")


@dataclass(frozen=True)
class Base:
    """Arma, armadura ou munição comum em que a mágica foi feita."""

    chave: str
    nome: str
    preco_pc: int


@dataclass(frozen=True)
class Variante:
    """Versão de um item. O nome vazio é a única versão."""

    nome: str = ""
    preco_pc: int | None = None
    raridade: str | None = None
    peso: str | None = None


@dataclass(frozen=True)
class Oferta:
    chave: str
    nome: str
    ref: Ref
    departamento: str
    tipo: str
    variantes: list[Variante]
    bases: list[Base] = field(default_factory=list)
    # Quantas unidades vêm por este preço.
    lote: int = 1
    sintonizacao: bool = False
    requisito: str | None = None
    consumivel: bool = False
    rejeitado: bool = False


class OfertaInvalida(ValueError):
    pass


def listar_ofertas(catalogo: Catalogo) -> list[Oferta]:
    registros = [item for categoria in CATEGORIAS for item in catalogo.listar(categoria)]
    return [item for registro in registros if (item := ofertar(registro, catalogo))]


def abrir_oferta(chave: str | None, catalogo: Catalogo) -> Oferta | None:
    for categoria in CATEGORIAS:
        if registro := catalogo.abrir(chave, categoria):
            return ofertar(registro, catalogo)
    return None


def ofertar(registro: Registro, catalogo: Catalogo | None) -> Oferta | None:
    if registro.categoria == "item_magico":
        return _item_magico(registro, catalogo)
    if registro.categoria == "veneno":
        preco = Variante(preco_pc=registro.dados["custo_pc"])
        tipo = f"Veneno de {registro.dados['tipo']}"
        return _oferta(registro, "Venenos", tipo, [preco], consumivel=True)
    return _equipamento(registro)


def achar_variante(oferta: Oferta, nome: str) -> Variante:
    for variante in oferta.variantes:
        if variante.nome == nome:
            return variante
    raise OfertaInvalida("Escolha uma versão deste item.")


def achar_base(oferta: Oferta, variante: Variante, chave: str | None, catalogo: Catalogo):
    """O item comum em que a mágica foi feita. No pergaminho, é a magia escrita nele."""
    if oferta.chave == PERGAMINHO_DE_MAGIA:
        magia = catalogo.abrir(chave, "magia")
        if chave is None:
            return None
        if magia is None or nome_do_circulo(magia.dados["circulo"]) != variante.nome:
            raise OfertaInvalida("Escolha uma magia do círculo do pergaminho.")
        return Base(magia.chave, magia.nome, 0)
    if len(oferta.bases) == 1:
        return oferta.bases[0]
    if not oferta.bases:
        return None
    for base in oferta.bases:
        if base.chave == chave:
            return base
    raise OfertaInvalida("Escolha o tipo de arma ou armadura.")


def preco_do_lote(variante: Variante, base: Base | None) -> int | None:
    """Vazio quando o livro não dá preço."""
    if variante.preco_pc is None:
        return None
    return variante.preco_pc + (base.preco_pc if base else 0)


def valor_de_venda(item: Item, quantidade: int, catalogo: Catalogo) -> int | None:
    """Metade do preço (Livro do Jogador, p. 213). Interpretação: vale também para item mágico."""
    oferta = abrir_oferta(item.chave, catalogo)
    if oferta is None:
        return None
    try:
        variante = achar_variante(oferta, item.variante)
        base = achar_base(oferta, variante, item.base, catalogo)
    except OfertaInvalida:
        return None
    preco = preco_do_lote(variante, base)
    return None if preco is None else preco * quantidade // (2 * oferta.lote)


def nome_completo(oferta: Oferta, variante: Variante, base: Base | None) -> str:
    raiz = NOME_COM_BONUS.sub("", oferta.nome)
    escolhida = base.nome if base and len(oferta.bases) != 1 else None
    if variante.nome.startswith("+"):
        return f"{escolhida or raiz} {variante.nome}"
    if variante.nome and (
        normalizar(variante.nome).split()[0] == normalizar(raiz).split()[0]
        or raiz == "Instrumento Musical"
    ):
        raiz, detalhes = variante.nome, [escolhida]
    elif oferta.chave == PERGAMINHO_DE_MAGIA and escolhida:
        detalhes = [escolhida]
    else:
        detalhes = [variante.nome, escolhida]
    texto = ", ".join(filter(None, detalhes))
    return f"{raiz} ({texto})" if texto else raiz


def nome_do_circulo(circulo: int) -> str:
    return f"{circulo}º círculo" if circulo else "Truque"


def bonus_magico(registro: Registro, variante: str) -> int:
    """Bônus que uma arma soma ao ataque e ao dano, ou que uma armadura soma à CA."""
    categoria = registro.dados["categoria"]
    if categoria in ("Arma", "Armadura") and re.fullmatch(r"\+\d", variante):
        return int(variante)
    procurado = {
        "Arma": BONUS_DE_ARMA, "Cajado": BONUS_DE_ARMA, "Armadura": BONUS_DE_ARMADURA,
    }.get(categoria)  # fmt: skip
    achado = procurado.search(registro.texto) if procurado else None
    # Na Lâmina Lunar o bônus vem de uma runa, que nem toda espada tem.
    if achado is None or "runa" in registro.texto[max(0, achado.start() - 40) : achado.start()]:
        return 0
    return int(achado[1])


def _oferta(registro: Registro, departamento: str, tipo: str, variantes: list[Variante], **extra):
    return Oferta(
        registro.chave, registro.nome, registro.ref, departamento, tipo, variantes,
        rejeitado=registro.rejeitado, **extra,
    )  # fmt: skip


def _equipamento(registro: Registro) -> Oferta | None:
    dados = registro.dados
    variantes = [
        Variante(nome.strip(), _em_cobre(valor, moeda), peso=peso or None)
        for nome, valor, moeda, peso in VARIANTE_COM_PRECO.findall(
            dados["detalhes"].get("Variantes", "")
        )
    ]
    if not variantes:
        if normalizar(dados["custo"] or "") == "varia":
            # É o título de um grupo, como "Foco Arcano". Os itens dele têm registro próprio.
            return None
        variantes = [Variante(preco_pc=dados["custo_pc"], peso=dados["peso"])]
    return _oferta(
        registro, _departamento(dados["tipo"]), dados["tipo"], variantes, lote=lote(registro)
    )


def _departamento(tipo: str) -> str:
    if tipo.startswith(("Armas", "Munição")):
        return "Armas"
    if tipo.startswith(("Armadura", "Escudo")):
        return "Armaduras"
    if tipo.startswith(("Foco", "Símbolo")):
        return "Esotéricos"
    if tipo in ("Montaria", "Veículo", "Arreio ou veículo de tração"):
        return "Montarias e veículos"
    if tipo.startswith(("Arma de fogo", "Explosivo")):
        return "Pólvora e armas de fogo"
    return "Ferramentas" if tipo == "Ferramenta" else "Aventura"


def lote(registro: Registro) -> int:
    """A munição é vendida em conjuntos."""
    conjunto = re.match(r"\d+", registro.dados["detalhes"].get("Quant.", ""))
    return int(conjunto[0]) if conjunto else 1


def _em_cobre(valor: str, moeda: str) -> int:
    return int(valor.replace(".", "")) * {"PO": 100, "PP": 10, "PC": 1}[moeda]


# Itens mágicos


def _item_magico(registro: Registro, catalogo: Catalogo) -> Oferta:
    dados = registro.dados
    categoria = dados["categoria"]
    consumivel = categoria in ("Poção", "Pergaminho") or registro.chave in CONSUMIVEIS
    if registro.chave == PERGAMINHO_DE_MAGIA:
        # p. 217: o dobro do custo de escrever.
        variantes = [
            Variante(nome_do_circulo(circulo), 200 * custo, raridade)
            for (circulo, custo), (_, raridade) in zip(
                enumerate(CUSTO_DE_ESCREVER), _versoes(registro), strict=False
            )
        ]
    else:
        variantes = [
            Variante(nome, _valor(raridade, consumivel=consumivel), raridade)
            for nome, raridade in _versoes(registro)
        ]
    bases = _bases(dados["subtipo"], catalogo)
    tamanho = 1
    if registro.chave == MUNICAO_COM_BONUS:
        # p. 296: dez unidades valem o mesmo que uma poção da mesma raridade.
        tamanho = 10
        bases = [Base(item.chave, item.nome, 0) for item in bases]
    elif categoria == "Cajado" and (cajado := catalogo.por_nome("equipamento", "Cajado")):
        # p. 216: o cajado mágico também serve de bastão, sem mudar de preço.
        bases = [Base(cajado.chave, cajado.nome, 0)]
    return _oferta(
        registro,
        DEPARTAMENTO_POR_CATEGORIA.get(categoria, "Esotéricos"),
        categoria,
        variantes,
        bases=bases,
        lote=tamanho,
        sintonizacao=dados["sintonizacao"],
        requisito=dados["sintonizacao_requisito"],
        consumivel=consumivel,
    )


def _valor(raridade: str, *, consumivel: bool) -> int | None:
    valor = VALOR_POR_RARIDADE.get(raridade)
    if valor is None:
        return None
    return valor * (50 if consumivel else 100)


def ler_raridade(texto: str) -> str | None:
    """O livro concorda a raridade com o nome do item: "rara", "muito raro", "lendária"."""
    limpo = normalizar(texto)
    for raiz, raridade in (
        ("muito rar", "Muito raro"), ("rar", "Raro"), ("incomu", "Incomum"), ("comu", "Comum"),
        ("lendari", "Lendário"), ("artefato", "Artefato"),
    ):  # fmt: skip
        if limpo.startswith(raiz):
            return raridade
    return None


def _versoes(registro: Registro) -> list[tuple[str, str]]:
    """Nome e raridade de cada versão do item."""
    dados = registro.dados
    if nomes := RARIDADE_COM_NOME.findall(dados["raridade_texto"]):
        return [
            (nome.strip(), ler_raridade(raridade))
            for raridade, nomes_juntos in nomes
            for nome in nomes_juntos.split(" ou ")
        ]
    if dados["raridades"]:
        return [("", dados["raridades"][0])]
    for linhas in registro.tabelas.values():
        if versoes := list(_versoes_da_tabela(linhas)):
            return versoes
    return [
        (nome.strip(), ler_raridade(raridade))
        for nome, raridade in TITULO_COM_RARIDADE.findall(registro.texto)
    ]


def _versoes_da_tabela(linhas: list[list[str]]) -> Iterable[tuple[str, str]]:
    for linha in linhas:
        raridade = next((lida for celula in linha[1:] if (lida := ler_raridade(celula))), None)
        if raridade:
            nome = linha[1] if FAIXA_DE_DADO.match(linha[0]) else linha[0]
            yield (nome_do_circulo(int(nome)) if nome.isdigit() else nome), raridade


def _bases(subtipo: str | None, catalogo: Catalogo) -> list[Base]:
    if not subtipo:
        return []
    texto = normalizar(subtipo)
    equipamentos = catalogo.listar("equipamento")
    armas = [item for item in equipamentos if item.dados["tipo"].startswith("Armas")]
    armaduras = [item for item in equipamentos if item.dados["tipo"].startswith("Armadura")]
    if texto == "simples ou marcial":
        achados = armas
    elif "corpo a corpo" in texto or texto == "municao":
        achados = [
            item for item in equipamentos
            if ("corpo a corpo" in texto and "Corpo a Corpo" in item.dados["tipo"])
            or ("municao" in texto and item.dados["tipo"] == "Munição")
        ]  # fmt: skip
    elif "media ou pesada" in texto:
        achados = [
            item for item in armaduras
            if normalizar(item.dados["tipo"]).split()[-1] in texto
            and f"exceto {normalizar(item.nome)}" not in texto
        ]  # fmt: skip
    else:
        nomes = re.split(r", | ou ", texto)
        achados = [
            item for nome in nomes
            if (item := catalogo.por_nome("equipamento", NOMES_DE_BASE.get(nome, nome)))
        ]  # fmt: skip
    return [
        Base(item.chave, item.nome, round((item.dados["custo_pc"] or 0) / lote(item)))
        for item in achados
    ]
