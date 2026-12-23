"""Ordens de bastião: o que cada instalação especial faz. Livro do Mestre, p. 336 a 350.

Cada opção diz quanto custa e o que acontece quando os dias terminam. Os dias e o custo vêm da
descrição da instalação; o que ela manda fazer com regras de outro lugar cita a página usada.
"""

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from app.rules_engine import dinheiro, loja
from app.rules_engine.bastiao import (
    GUILDAS,
    JARDINS,
    Bastiao,
    Defensor,
    Guardado,
    Instalacao,
    Trabalho,
    alojados,
    vagas,
)
from app.rules_engine.catalogo import Catalogo
from app.rules_engine.sorteio import Dado, jogar

PO = 100
# Livro do Jogador, p. 233: dias para escrever um pergaminho de cada círculo.
DIAS_DE_PERGAMINHO = (1, 1, 3, 5, 10, 25, 40, 50, 60, 120)
# p. 221: dias e custo em PO.
CRIAR_ITEM_MAGICO = {"Comum": (5, 50), "Incomum": (10, 200)}
# p. 349 e 350: tamanho e custo em PO.
CRIATURAS = {
    "Abutre gigante": ("Grande", 1_000), "Chacal": ("Pequeno", 50),
    "Cobra constritora": ("Grande", 250), "Crocodilo": ("Grande", 500), "Hiena": ("Médio", 50),
    "Leão": ("Grande", 1_000), "Lobo atroz": ("Grande", 1_000), "Macaco": ("Médio", 500),
    "Pantera": ("Médio", 250), "Tigre": ("Grande", 1_000), "Urso negro": ("Médio", 500),
    "Urso pardo": ("Grande", 1_000), "Urso-coruja": ("Grande", 3_500),
}  # fmt: skip
CUSTO_POR_ND = {"0 ou 1/8": 50, "1/4": 250, "1/2": 500, "1": 1_000, "2": 2_000, "3": 3_500}
OUTRA_CRIATURA = "Outra, combinada com o Mestre"
# p. 349: quatro Grandes; quatro Pequenas ou Médias ocupam o lugar de uma Grande.
LUGARES_NO_ZOOLOGICO = 16
# Livro do Jogador, p. 225.
FOCOS_ARCANOS = ("Cajado (também um Bastão)", "Cetro", "Cristal", "Orbe", "Varinha")
# p. 346: maior resultado do d100 e jogada dos ganhos, em PO.
APOSTAS = ((50, "1d6 × 10"), (85, "2d6 × 10"), (95, "4d6 × 10"), (100, "10d6 × 10"))
# p. 341 e 342
VENENOS_DA_ESTUFA = ("Sangue de Assassino", "Malícia", "Tintura Pálida", "Soro da Verdade")
VENENOS_DO_LABORATORIO = ("Fumaça de Othur Queimado", "Essência de Éter", "Torpor")
# p. 342: colheita, nome no Livro do Jogador e quantidade.
COLHEITAS = {
    "Canteiro de ervas": (
        ("10 kits de curandeiro", "Kit de Curandeiro", 10), ("1 poção de cura", "Poção de Cura", 1),
    ),
    "Decorativo": (
        ("10 buquês de flores", "", 10), ("10 frascos de perfume", "Perfume", 10),
        ("10 velas", "Vela", 10),
    ),
    "Horta de alimentos": (("100 dias de rações", "Rações", 100),),
    "Horto de venenos": (
        ("2 frascos de antitoxina", "Antitoxina", 2),
        ("1 frasco de veneno básico", "Veneno Básico", 1),
    ),
}  # fmt: skip


class OrdemInvalida(ValueError):
    pass


@dataclass(frozen=True)
class CampoDaOrdem:
    """O que a pessoa informa ao dar a ordem.

    `equipamento` é a chave de um item do Livro do Jogador; `guardado`, o id de um item do bastião.
    """

    nome: str
    rotulo: str
    tipo: str = "texto"  # texto, numero, escolha, equipamento ou guardado
    opcoes: tuple[str, ...] = ()
    minimo: int = 0
    maximo: int = 1_000_000
    opcional: bool = False


@dataclass(frozen=True)
class ItemMagico:
    raridade: str
    chave: str | None


@dataclass
class Contexto:
    """O que uma ordem precisa saber para ser orçada e concluída."""

    bastiao: Bastiao
    nivel: int
    catalogo: Catalogo
    # Itens mágicos comuns e incomuns de cada tema, das tabelas do cap. 7.
    itens: Mapping[str, Mapping[str, ItemMagico]]
    dado: Dado
    novo_id: Callable[[], str]
    # Uma jogada na tabela com este título: o texto e, se houver, a chave do item.
    sortear: Callable[[str], tuple[str, str | None]]
    renda_pc: int = 0
    textos: list[str] = field(default_factory=list)

    def anotar(self, texto: str) -> None:
        self.textos.append(texto)

    def receber(self, valor_pc: int) -> None:
        self.renda_pc += valor_pc

    def guardar(
        self, nome: str, quantidade: int = 1, *, chave: str | None = None, notas: str = ""
    ) -> None:
        self.bastiao.guardados.append(Guardado(self.novo_id(), nome, quantidade, chave, notas))
        vezes = f"{quantidade} × " if quantidade > 1 else ""
        self.anotar(f"Guardado no bastião: {vezes}{nome}.")

    def guardar_do_livro(self, nome: str, quantidade: int = 1) -> None:
        registro = self.catalogo.por_nome("equipamento", nome)
        self.guardar(
            registro.nome if registro else nome, quantidade,
            chave=registro.chave if registro else None,
        )  # fmt: skip

    def por_nivel(self, *faixas: tuple[int, int]) -> int:
        return next(valor for minimo, valor in reversed(faixas) if self.nivel >= minimo)


@dataclass(frozen=True)
class Pedido:
    """Uma ordem com o que a pessoa preencheu."""

    contexto: Contexto
    instalacao: Instalacao
    valores: Mapping[str, str]

    def texto(self, nome: str) -> str:
        return self.valores.get(nome, "").strip()

    def numero(self, nome: str) -> int:
        return int(self.valores.get(nome) or 0)


@dataclass(frozen=True)
class Orcamento:
    dias: int
    custo_pc: int = 0
    detalhe: str = ""


Campos = tuple[CampoDaOrdem, ...]


@dataclass(frozen=True)
class Opcao:
    id: str
    nome: str
    # Vazia quando é uma instrução ao contratado, e não uma ordem de bastião.
    ordem: str
    orcar: Callable[[Pedido], Orcamento]
    concluir: Callable[[Pedido], None]
    campos: Campos | Callable[[Contexto, Instalacao], Campos] = ()
    nivel: int = 0
    # Dia do trabalho em que algo acontece antes do fim.
    marco: tuple[int, Callable[[Pedido], None]] | None = None
    aviso: str = ""

    def abrir_campos(self, contexto: Contexto, instalacao: Instalacao) -> Campos:
        return self.campos(contexto, instalacao) if callable(self.campos) else self.campos


def _dias(quantos: int = 7, custo_po: int = 0, campo: str = "") -> Callable[[Pedido], Orcamento]:
    return lambda p: Orcamento(quantos, custo_po * PO, p.texto(campo) if campo else "")


def _anotar(texto: str) -> Callable[[Pedido], None]:
    return lambda p: p.contexto.anotar(texto)


# Comerciar


def _orcar_compra(p: Pedido) -> Orcamento:
    return Orcamento(7, p.numero("valor") * PO, p.texto("item"))


def _concluir_compra(p: Pedido) -> None:
    p.contexto.guardar(p.texto("item"), notas=f"Comprado por {p.numero('valor')} PO.")


def _campos_do_armazem(contexto: Contexto, _: Instalacao) -> Campos:
    limite = contexto.por_nivel((0, 500), (9, 2_000), (13, 5_000))
    return (
        CampoDaOrdem("item", "O que comprar"),
        CampoDaOrdem("valor", "Preço total em PO", "numero", minimo=1, maximo=limite),
    )


COMPRA_DE_ANIMAL = (
    CampoDaOrdem("item", "Montaria"), CampoDaOrdem("valor", "Preço em PO", "numero", minimo=1),
)  # fmt: skip
VENDA = (
    CampoDaOrdem("guardado", "O que vender", "guardado", opcional=True),
    CampoDaOrdem("valor", "Preço padrão em PO", "numero", minimo=1),
)


def _orcar_venda(p: Pedido) -> Orcamento:
    guardado = p.texto("guardado")
    item = next((g for g in p.contexto.bastiao.guardados if g.id == guardado), None)
    if guardado and item is None:
        raise OrdemInvalida("Este item não está guardado no bastião.")
    return Orcamento(7, detalhe=item.nome if item else f"{p.numero('valor')} PO em mercadorias")


def _concluir_venda(*lucros: tuple[int, int]) -> Callable[[Pedido], None]:
    def concluir(p: Pedido) -> None:
        contexto = p.contexto
        contexto.bastiao.guardados = [
            item for item in contexto.bastiao.guardados if item.id != p.texto("guardado")
        ]
        lucro = contexto.por_nivel(*lucros)
        valor = p.numero("valor") * (100 + lucro)
        contexto.receber(valor)
        contexto.anotar(f"Vendido por {dinheiro.escrever(valor)}, {lucro}% acima do preço padrão.")

    return concluir


def _orcar_arsenal(p: Pedido) -> Orcamento:
    bastiao = p.contexto.bastiao
    if p.instalacao.abastecido:
        raise OrdemInvalida("O arsenal já está abastecido.")
    custo = (100 + 100 * len(bastiao.defensores)) * PO
    ferreiro = any(item.tipo == "oficina-de-ferreiro" for item in bastiao.instalacoes)
    return Orcamento(7, custo // 2 if ferreiro else custo)


def _concluir_arsenal(p: Pedido) -> None:
    p.instalacao.abastecido = True
    p.contexto.anotar("Arsenal abastecido: no próximo ataque, jogue d8 no lugar de d6.")


def _concluir_apostas(p: Pedido) -> None:
    valor = p.contexto.dado(100)
    expressao = next(jogada for ate, jogada in APOSTAS if valor <= ate)
    ganhos = jogar(expressao, p.contexto.dado)
    p.contexto.receber(ganhos.total * PO)
    p.contexto.anotar(f"Casa de apostas (d100: {valor}): {expressao} = {ganhos.total} PO.")


# Criar


def _guardar(nome: str, quantidade: int = 1) -> Callable[[Pedido], None]:
    return lambda p: p.contexto.guardar_do_livro(nome, quantidade)


FABRICAR = (
    CampoDaOrdem("equipamento", "O que fabricar", "equipamento"),
    CampoDaOrdem("quantidade", "Quantidade", "numero", minimo=1, maximo=1_000),
)


def _equipamento(p: Pedido):
    registro = p.contexto.catalogo.abrir(p.texto("equipamento"), "equipamento")
    if registro is None:
        raise OrdemInvalida("Escolha um equipamento do Livro do Jogador.")
    if not registro.dados["custo_pc"]:
        raise OrdemInvalida(f"O livro não dá preço para {registro.nome}.")
    return registro


def _orcar_fabricacao(p: Pedido) -> Orcamento:
    """Livro do Jogador, p. 233: metade do preço, e um dia para cada 10 PO do preço cheio."""
    registro, quantidade = _equipamento(p), p.numero("quantidade")
    # O preço da munição é o do lote.
    lotes = -(-quantidade // loja.lote(registro))
    preco = registro.dados["custo_pc"] * lotes
    return Orcamento(max(1, -(-preco // (10 * PO))), preco // 2, f"{quantidade} × {registro.nome}")


def _concluir_fabricacao(p: Pedido) -> None:
    registro = _equipamento(p)
    p.contexto.guardar(registro.nome, p.numero("quantidade"), chave=registro.chave)


def _item_magico(tema: str, nivel: int = 9) -> Opcao:
    def campos(contexto: Contexto, _: Instalacao) -> Campos:
        return (
            CampoDaOrdem(
                "item", "Item mágico", "escolha", tuple(sorted(contexto.itens.get(tema, {})))
            ),
            CampoDaOrdem("base", "Preço do item comum em PO, se houver", "numero", opcional=True),
        )

    def orcar(p: Pedido) -> Orcamento:
        item = p.contexto.itens[tema][p.texto("item")]
        base = p.numero("base") * PO
        if item.chave == loja.PERGAMINHO_DE_MAGIA:
            # As tabelas citam mais de um círculo. Vale o maior, que é o mais caro.
            circulo = max(map(int, re.findall(r"(\d)º", p.texto("item"))), default=0)
            custo, dias = loja.CUSTO_DE_ESCREVER[circulo], DIAS_DE_PERGAMINHO[circulo]
            return Orcamento(dias, custo * PO, p.texto("item"))
        dias, custo = CRIAR_ITEM_MAGICO[item.raridade]
        registro = p.contexto.catalogo.abrir(item.chave, "item_magico")
        pocao = registro is not None and registro.dados["categoria"] == "Poção"
        if pocao or item.chave in loja.CONSUMIVEIS:
            dias, custo = -(-dias // 2), custo / 2
        return Orcamento(dias, int(custo * PO) + base, p.texto("item"))

    def concluir(p: Pedido) -> None:
        item = p.contexto.itens.get(tema, {}).get(p.texto("item"))
        p.contexto.guardar(p.texto("item"), chave=item.chave if item else None)

    singular = {"Arcanos": "Arcano", "Bélicos": "Armamento", "Religiosos": "Religioso",
                "Utilitários": "Utilitário"}[tema]  # fmt: skip
    return Opcao(
        "item-magico", f"Item mágico ({singular})", "Criar", orcar, concluir, campos, nivel,
        aviso="Se o item conjura magias, quem o cria é o personagem, com elas preparadas (p. 221).",
    )  # fmt: skip


def _veneno(nomes: tuple[str, ...], ordem: str, *, metade_do_preco: bool) -> Opcao:
    def registro(p: Pedido):
        return p.contexto.catalogo.por_nome("veneno", p.texto("veneno"))

    def orcar(p: Pedido) -> Orcamento:
        veneno = registro(p)
        if not metade_do_preco:
            return Orcamento(7, detalhe=p.texto("veneno"))
        if veneno is None:
            raise OrdemInvalida("Importe o Livro do Mestre para saber o preço do veneno.")
        return Orcamento(7, veneno.dados["custo_pc"] // 2, veneno.nome)

    def concluir(p: Pedido) -> None:
        veneno = registro(p)
        p.contexto.guardar(p.texto("veneno"), chave=veneno.chave if veneno else None)

    campo = CampoDaOrdem("veneno", "Veneno", "escolha", nomes)
    return Opcao("veneno", "Veneno", ordem, orcar, concluir, (campo,))


def _orcar_agua_benta(p: Pedido) -> Orcamento:
    extra = p.numero("extra")
    if extra % 100:
        raise OrdemInvalida("O gasto extra é de 100 em 100 PO.")
    return Orcamento(7, extra * PO, f"mais {extra // 100}d8 de dano" if extra else "")


def _concluir_agua_benta(p: Pedido) -> None:
    dados = p.numero("extra") // 100
    registro = p.contexto.catalogo.por_nome("equipamento", "Água Benta")
    p.contexto.guardar(
        "Água Benta", chave=registro.chave if registro else None,
        notas=f"Causa mais {dados}d8 de dano (Mestre, p. 344)." if dados else "",
    )  # fmt: skip


def _magias_do_scriptorium(contexto: Contexto, _: Instalacao) -> Campos:
    """p. 347: magias de Clérigo ou Mago, até o 3º círculo."""
    nomes = tuple(
        item.nome
        for item in contexto.catalogo.listar("magia")
        if item.dados["circulo"] <= 3 and {"Clérigo", "Mago"} & set(item.dados["classes"])
    )
    return (CampoDaOrdem("magia", "Magia", "escolha", nomes),)


def _orcar_pergaminho(p: Pedido) -> Orcamento:
    circulo = p.contexto.catalogo.por_nome("magia", p.texto("magia")).dados["circulo"]
    return Orcamento(
        DIAS_DE_PERGAMINHO[circulo], loja.CUSTO_DE_ESCREVER[circulo] * PO, p.texto("magia")
    )


# Coletar


def _campos_do_jardim(_: Contexto, instalacao: Instalacao) -> Campos:
    return tuple(
        CampoDaOrdem(
            f"colheita_{indice}",
            f"Colheita: {tipo.lower()}",
            "escolha",
            tuple(nome for nome, _, _ in COLHEITAS[tipo]),
        )  # fmt: skip
        for indice, tipo in enumerate(instalacao.preparo)
        if tipo in COLHEITAS
    )


def _orcar_jardim(p: Pedido) -> Orcamento:
    if not p.instalacao.preparo:
        raise OrdemInvalida("Escolha antes o tipo do jardim.")
    return Orcamento(7, detalhe=", ".join(p.valores.values()))


def _concluir_jardim(p: Pedido) -> None:
    for escolha in p.valores.values():
        for colheitas in COLHEITAS.values():
            for nome, livro, quantidade in colheitas:
                if nome != escolha:
                    continue
                if livro:
                    p.contexto.guardar_do_livro(livro, quantidade)
                else:
                    p.contexto.guardar("Buquê de flores", quantidade, notas="Vale 5 PO cada um.")


def _campos_da_troca(_: Contexto, instalacao: Instalacao) -> Campos:
    return (
        CampoDaOrdem(
            "antigo", "Jardim que muda", "escolha", tuple(dict.fromkeys(instalacao.preparo))
        ),
        CampoDaOrdem("novo", "Passa a ser", "escolha", JARDINS),
    )


def _concluir_troca(p: Pedido) -> None:
    preparo = p.instalacao.preparo
    if p.texto("antigo") in preparo:
        preparo[preparo.index(p.texto("antigo"))] = p.texto("novo")
    p.contexto.anotar(f"O jardim agora é: {p.texto('novo').lower()}.")


# Recrutar


def _orcar_defensores(p: Pedido) -> Orcamento:
    livres = vagas(p.instalacao) - len(alojados(p.contexto.bastiao, p.instalacao))
    if livres <= 0:
        raise OrdemInvalida("Este quartel está totalmente ocupado.")
    return Orcamento(7, detalhe=f"até {min(livres, p.numero('quantos'))}")


def _concluir_defensores(p: Pedido) -> None:
    bastiao = p.contexto.bastiao
    livres = vagas(p.instalacao) - len(alojados(bastiao, p.instalacao))
    quantos = max(0, min(livres, p.numero("quantos")))
    for _ in range(quantos):
        numero = len(bastiao.defensores) + 1
        bastiao.defensores.append(
            Defensor(p.contexto.novo_id(), f"Defensor {numero}", p.instalacao.id)
        )
    p.contexto.anotar(f"Defensores recrutados: {quantos}.")


def _concluir_conjurador(p: Pedido) -> None:
    valor = p.contexto.dado(20)
    if valor % 2:
        p.contexto.anotar(f"O conjurador recusou o convite (d20: {valor}, ímpar).")
        return
    p.contexto.bastiao.conjurador_dias = 14
    circulo = 8 if p.contexto.nivel >= 17 else 4
    p.contexto.anotar(
        f"Um conjurador aceitou o convite (d20: {valor}, par). Fica 14 dias ou até conjurar uma "
        f"magia de Mago de até {circulo}º círculo. Componentes com preço são por sua conta."
    )


def _orcar_soldados(p: Pedido) -> Orcamento:
    bastiao = p.contexto.bastiao
    if bastiao.exercito:
        raise OrdemInvalida("O exército atual precisa se dispersar antes.")
    if p.numero("tenentes") > bastiao.tenentes:
        raise OrdemInvalida(f"São {bastiao.tenentes} tenentes.")
    return Orcamento(7, detalhe=p.texto("montados").lower())


def _concluir_soldados(p: Pedido) -> None:
    montados = p.texto("montados") == "Montados"
    guardas = p.numero("tenentes") * (20 if montados else 100)
    p.contexto.bastiao.exercito = guardas
    custo = guardas * (2 if montados else 1)
    p.contexto.anotar(f"Exército de {guardas} guardas. A comida custa {custo} PO por dia.")


def _orcar_tenente(p: Pedido) -> Orcamento:
    if p.contexto.bastiao.tenentes >= 10:
        raise OrdemInvalida("O máximo é de dez tenentes.")
    return Orcamento(7)


def _concluir_tenente(p: Pedido) -> None:
    p.contexto.bastiao.tenentes += 1
    p.contexto.anotar(f"Novo tenente. Agora são {p.contexto.bastiao.tenentes}.")


ZOOLOGICO = (
    CampoDaOrdem("criatura", "Criatura", "escolha", (*CRIATURAS, OUTRA_CRIATURA)),
    CampoDaOrdem("nome", "Nome da outra criatura", opcional=True),
    CampoDaOrdem(
        "tamanho", "Tamanho dela", "escolha", ("Pequeno", "Médio", "Grande"), opcional=True
    ),
    CampoDaOrdem("nd", "Nível de Desafio dela", "escolha", tuple(CUSTO_POR_ND), opcional=True),
)


def _criatura(p: Pedido) -> tuple[str, str, int]:
    escolha = p.texto("criatura")
    if escolha != OUTRA_CRIATURA:
        return escolha, *CRIATURAS[escolha]
    if not (p.texto("nome") and p.texto("tamanho") and p.texto("nd")):
        raise OrdemInvalida("Diga o nome, o tamanho e o Nível de Desafio da criatura.")
    return p.texto("nome"), p.texto("tamanho"), CUSTO_POR_ND[p.texto("nd")]


def _orcar_criatura(p: Pedido) -> Orcamento:
    nome, tamanho, custo = _criatura(p)
    ocupado = sum(_lugares(d.tamanho) for d in alojados(p.contexto.bastiao, p.instalacao))
    if ocupado + _lugares(tamanho) > LUGARES_NO_ZOOLOGICO:
        raise OrdemInvalida(f"Não cabe mais uma criatura de tamanho {tamanho}.")
    return Orcamento(7, custo * PO, nome)


def _lugares(tamanho: str) -> int:
    return 4 if tamanho == "Grande" else 1


def _concluir_criatura(p: Pedido) -> None:
    nome, tamanho, _ = _criatura(p)
    p.contexto.bastiao.defensores.append(
        Defensor(p.contexto.novo_id(), nome, p.instalacao.id, tamanho=tamanho)
    )
    p.contexto.anotar(f"{nome} chegou ao zoológico e conta como defensor.")


# p. 347. A guilda escolhida diz o que aparece no formulário.
def _campos_da_guilda(_: Contexto, instalacao: Instalacao) -> Campos:
    guilda = instalacao.preparo[0] if instalacao.preparo else ""
    return {
        GUILDAS[0]: (
            CampoDaOrdem("alvo", "Fera caçada, de ND 2 ou inferior"),
            CampoDaOrdem("destino", "Destino", "escolha", ("Capturar", "Matar")),
        ),
        GUILDAS[1]: (),
        GUILDAS[2]: (CampoDaOrdem("pagamento", "Pagamento", "escolha", ("500 PO", "Favor")),),
        GUILDAS[3]: (
            CampoDaOrdem("alvo", "Veículo"),
            CampoDaOrdem("valor", "Preço em PO", "numero", minimo=1),
        ),
        GUILDAS[4]: (CampoDaOrdem("alvo", "Objeto não mágico a roubar"),),
        GUILDAS[5]: (
            CampoDaOrdem("quadrados", "Quadrados de muralha", "numero", minimo=1, maximo=1_000),
        ),
    }.get(guilda, (CampoDaOrdem("alvo", "Tarefa combinada com o Mestre"),))  # fmt: skip


def _orcar_guilda(p: Pedido) -> Orcamento:
    guilda, alvo = _guilda(p), p.texto("alvo")
    if guilda in (GUILDAS[0], GUILDAS[4]):
        return Orcamento(jogar("1d6 + 1", p.contexto.dado).total, detalhe=alvo)
    if guilda == GUILDAS[3]:
        valor = p.numero("valor")
        return Orcamento(max(1, -(-valor // 1_000)), valor * PO, alvo)
    if guilda == GUILDAS[5]:
        quadrados = p.numero("quadrados")
        return Orcamento(quadrados, detalhe=f"{quadrados} quadrados de muralha")
    return Orcamento(7, detalhe=alvo or p.texto("pagamento"))


def _guilda(p: Pedido) -> str:
    return p.instalacao.preparo[0] if p.instalacao.preparo else ""


def _concluir_guilda(p: Pedido) -> None:
    contexto, guilda, alvo = p.contexto, _guilda(p), p.texto("alvo")
    if guilda == GUILDAS[0]:
        if p.texto("destino") == "Capturar":
            contexto.anotar(f"{alvo}: capturada. Pode ir para o zoológico, se houver espaço.")
        else:
            contexto.anotar(f"{alvo}: morta. O troféu pode ir para a sala de troféus.")
    elif guilda == GUILDAS[1]:
        contexto.guardar("Barril de cerveja de 160 litros", 50, notas="Vale 10 PO cada um.")
    elif guilda == GUILDAS[2]:
        if p.texto("pagamento") == "500 PO":
            contexto.receber(500 * PO)
            contexto.anotar("Pagamento pelos confeitos: 500 PO.")
        else:
            contexto.anotar("O anfitrião do evento ficou devendo um favor.")
    elif guilda in (GUILDAS[3], GUILDAS[4]):
        contexto.guardar(alvo)
        if guilda == GUILDAS[4]:
            contexto.anotar("O Mestre decide se há risco de retaliação.")
    elif guilda == GUILDAS[5]:
        contexto.bastiao.muralha_quadrados += p.numero("quadrados")
        contexto.anotar(f"Muralha: mais {p.numero('quadrados')} quadrados prontos.")
    else:
        contexto.anotar(f"Tarefa concluída: {alvo}.")


# Fortalecer e pesquisar


def _concluir_treino(p: Pedido) -> None:
    treinador = p.instalacao.preparo[0].lower() if p.instalacao.preparo else "treinador"
    p.contexto.anotar(
        f"Quem treinou 8 horas por dia, nos 7 dias, ganha o benefício do {treinador} por 7 dias."
    )


def _concluir_paz(p: Pedido) -> None:
    p.contexto.bastiao.paz_interior = True
    p.contexto.anotar("No próximo evento, jogue duas vezes e escolha um dos resultados.")


def _concluir_observatorio(p: Pedido) -> None:
    valor = p.contexto.dado(20)
    if valor % 2:
        p.contexto.anotar(
            f"d20: {valor}, ímpar. Você ou outra criatura ganha a Mercê da Visão no Escuro, a do "
            "Heroísmo ou a da Vitalidade, à sua escolha."
        )
    else:
        p.contexto.anotar(f"d20: {valor}, par. Nada acontece.")


def _concluir_ensaios(p: Pedido) -> None:
    dado = p.contexto.por_nivel((0, 6), (13, 8), (17, 10))
    p.contexto.anotar(
        "Os ensaios terminaram. Quem contribuiu faz um teste de Carisma (Atuação) CD 15. Se houver "
        f"mais sucessos do que falhas, cada um ganha um dado de teatro (d{dado})."
    )


def _concluir_bugiganga(p: Pedido) -> None:
    valor = p.contexto.dado(20)
    if valor % 2:
        p.contexto.anotar(f"Nada de útil foi encontrado (d20: {valor}, ímpar).")
        return
    nome, chave = p.contexto.sortear("Utilitários — Comuns")
    p.contexto.anotar(f"d20: {valor}, par.")
    p.contexto.guardar(nome, chave=chave)


ASSUNTO = (CampoDaOrdem("assunto", "Assunto"),)
INFORMACOES = _anotar(
    "Pesquisa concluída. O Mestre conta até três informações importantes que você não sabia."
)
CONHECIMENTO = Opcao(
    "conhecimento", "Conhecimento", "Pesquisar", _dias(campo="assunto"), INFORMACOES, ASSUNTO
)

OPCOES: dict[str, tuple[Opcao, ...]] = {
    "area-de-treinamento": (
        Opcao("treinamento", "Treinamento", "Fortalecer", _dias(), _concluir_treino),
    ),
    "armazem": (
        Opcao(
            "comprar", "Comprar bens", "Comerciar", _orcar_compra, _concluir_compra,
            _campos_do_armazem,
        ),
        Opcao(
            "vender", "Vender bens", "Comerciar", _orcar_venda,
            _concluir_venda((0, 10), (9, 20), (13, 50), (17, 100)), VENDA,
        ),
    ),
    "arquivo": (
        Opcao(
            "conhecimentos-uteis", "Conhecimentos úteis", "Pesquisar", _dias(campo="assunto"),
            _anotar("O contratado aprendeu o que a magia Lendas e Histórias revelaria."), ASSUNTO,
        ),
    ),
    "arsenal": (
        Opcao("estoque", "Estoque do arsenal", "Comerciar", _orcar_arsenal, _concluir_arsenal),
    ),
    "biblioteca": (
        Opcao(
            "conhecimento", "Conhecimento específico", "Pesquisar", _dias(campo="assunto"),
            INFORMACOES, ASSUNTO,
        ),
    ),
    "camara-de-meditacao": (
        Opcao("paz-interior", "Paz interior", "Fortalecer", _dias(), _concluir_paz),
    ),
    "circulo-de-teleporte": (
        Opcao("conjurador", "Conjurador", "Recrutar", _dias(), _concluir_conjurador),
    ),
    "estabulo": (
        Opcao(
            "comprar", "Comprar animais", "Comerciar", _orcar_compra, _concluir_compra,
            COMPRA_DE_ANIMAL,
        ),
        Opcao(
            "vender", "Vender animais", "Comerciar", _orcar_venda,
            _concluir_venda((0, 20), (13, 50), (17, 100)), VENDA,
        ),
    ),
    "estudio-arcano": (
        Opcao(
            "foco", "Foco arcano", "Criar", _dias(campo="foco"),
            lambda p: p.contexto.guardar_do_livro(p.texto("foco")),
            (CampoDaOrdem("foco", "Foco", "escolha", FOCOS_ARCANOS),),
        ),
        _item_magico("Arcanos"),
        Opcao("livro", "Livro em branco", "Criar", _dias(7, 10), _guardar("Livro em branco")),
    ),
    "estufa": (
        Opcao(
            "ervas", "Ervas medicinais", "Coletar", _dias(),
            lambda p: p.contexto.guardar(
                "Poção de Cura (maior)", chave="dmg:item_magico:pocao-de-cura"
            ),
        ),
        _veneno(VENENOS_DA_ESTUFA, "Coletar", metade_do_preco=False),
    ),
    "jardim": (
        Opcao(
            "colher", "Itens do jardim", "Coletar", _orcar_jardim, _concluir_jardim,
            _campos_do_jardim,
        ),
        Opcao(
            "trocar", "Mudar o tipo do jardim", "",
            lambda p: Orcamento(21, detalhe=p.texto("novo")), _concluir_troca, _campos_da_troca,
        ),
    ),
    "laboratorio": (
        Opcao(
            "suprimentos", "Suprimentos de alquimista", "Criar", _orcar_fabricacao,
            _concluir_fabricacao, FABRICAR,
            aviso="Só o que se faz com suprimentos de alquimista (Jogador, p. 221).",
        ),
        _veneno(VENENOS_DO_LABORATORIO, "Criar", metade_do_preco=True),
    ),
    "observatorio": (
        Opcao("descoberta", "Descoberta mística", "Fortalecer", _dias(), _concluir_observatorio),
    ),
    "oficina": (
        Opcao(
            "aventura", "Equipamento de aventura", "Criar", _orcar_fabricacao,
            _concluir_fabricacao, FABRICAR,
            aviso="Só o que se faz com as ferramentas desta oficina.",
        ),
        _item_magico("Utilitários"),
    ),
    "oficina-de-ferreiro": (
        Opcao(
            "ferreiro", "Ferramentas de ferreiro", "Criar", _orcar_fabricacao,
            _concluir_fabricacao, FABRICAR,
            aviso="Só o que se faz com ferramentas de ferreiro (Jogador, p. 220).",
        ),
        _item_magico("Bélicos"),
    ),
    "quartel": (
        Opcao(
            "defensores", "Defensores do bastião", "Recrutar", _orcar_defensores,
            _concluir_defensores,
            (CampoDaOrdem("quantos", "Quantos", "numero", minimo=1, maximo=4),),
        ),
    ),
    "relicario": (
        Opcao(
            "talisma", "Talismã", "Coletar", _dias(),
            lambda p: p.contexto.guardar(
                "Talismã",
                notas="Substitui uma vez componentes de até 1.000 PO. Para usar de novo, devolva "
                "ao relicário e dê outra ordem (Mestre, p. 344).",
            ),
        ),
    ),
    "sacristia": (
        Opcao(
            "agua-benta", "Água benta", "Criar", _orcar_agua_benta, _concluir_agua_benta,
            (CampoDaOrdem("extra", "Gasto extra em PO, de 100 em 100", "numero", maximo=500,
                   opcional=True),),
        ),
        _item_magico("Religiosos", 0),
    ),
    "sala-de-guerra": (
        Opcao(
            "soldados", "Soldados", "Recrutar", _orcar_soldados, _concluir_soldados,
            (
                CampoDaOrdem("tenentes", "Tenentes enviados", "numero", minimo=1, maximo=10),
                CampoDaOrdem("montados", "Os guardas vão", "escolha", ("A pé", "Montados")),
            ),
        ),
        Opcao("tenente", "Tenente", "Recrutar", _orcar_tenente, _concluir_tenente),
    ),
    "sala-de-trofeus": (
        Opcao("bugiganga", "Bugiganga valiosa", "Pesquisar", _dias(), _concluir_bugiganga),
        CONHECIMENTO,
    ),
    "salao-de-jogos": (
        Opcao("apostas", "Casa de apostas", "Comerciar", _dias(), _concluir_apostas),
    ),
    "sanctum": (
        Opcao(
            "ritos", "Ritos fortificantes", "Fortalecer", _dias(campo="quem"),
            lambda p: p.contexto.anotar(
                f"{p.texto('quem')} ganha Pontos de Vida Temporários iguais ao próprio nível a "
                "cada Descanso Longo, por 7 dias."
            ),
            (CampoDaOrdem("quem", "Quem recebe"),),
        ),
    ),
    "santuario": (
        Opcao(
            "foco", "Foco sagrado", "Criar", _dias(campo="foco"),
            lambda p: p.contexto.guardar(p.texto("foco")),
            (CampoDaOrdem("foco", "Foco", "escolha",
                   ("Foco druídico (cajado de madeira)", "Símbolo sagrado")),),
        ),
    ),
    "scriptorium": (
        Opcao(
            "papeis", "Papéis", "Criar",
            lambda p: Orcamento(7, p.numero("copias") * PO, p.texto("titulo")),
            lambda p: p.contexto.guardar(p.texto("titulo"), p.numero("copias")),
            (CampoDaOrdem("titulo", "O que imprimir"),
             CampoDaOrdem("copias", "Cópias", "numero", minimo=1, maximo=50)),
        ),
        Opcao(
            "pergaminho", "Pergaminho de magia", "Criar", _orcar_pergaminho,
            lambda p: p.contexto.guardar(
                f"Pergaminho de Magia: {p.texto('magia')}", chave=loja.PERGAMINHO_DE_MAGIA
            ),
            _magias_do_scriptorium,
        ),
        Opcao(
            "replica", "Réplica de livro", "Criar", _dias(campo="livro"),
            lambda p: p.contexto.guardar(f"Cópia de {p.texto('livro')}"),
            (CampoDaOrdem("livro", "Livro copiado"),), aviso="Pede um livro em branco.",
        ),
    ),
    "sede-de-guilda": (
        Opcao(
            "tarefa", "Tarefa de guilda", "Recrutar", _orcar_guilda, _concluir_guilda,
            _campos_da_guilda,
        ),
    ),
    "semiplano": (
        Opcao(
            "resiliencia", "Resiliência arcana", "Fortalecer", _dias(),
            lambda p: p.contexto.anotar(
                f"As runas duram 7 dias. Um Descanso Longo no semiplano dá "
                f"{5 * p.contexto.nivel} Pontos de Vida Temporários."
            ),
        ),
    ),
    "taverna": (
        Opcao(
            "informacoes", "Obter informações", "Pesquisar", _dias(campo="assunto"),
            _anotar(
                "Os espiões contam o que houve de importante a até 15 quilômetros. Eles também "
                "podem localizar uma criatura conhecida a até 75 quilômetros."
            ),
            (CampoDaOrdem("assunto", "O que saber", opcional=True),),
        ),
    ),
    "teatro": (
        Opcao(
            "evento", "Evento teatral", "Fortalecer", _dias(21, campo="producao"),
            _anotar("A primeira semana de apresentações terminou. Elas podem continuar."),
            (CampoDaOrdem("producao", "Produção"),), marco=(14, _concluir_ensaios),
        ),
    ),
    "zoologico": (
        Opcao("criatura", "Criatura", "Recrutar", _orcar_criatura, _concluir_criatura, ZOOLOGICO),
    ),
}  # fmt: skip


def achar_opcao(instalacao: Instalacao, opcao_id: str) -> Opcao | None:
    return next((item for item in OPCOES.get(instalacao.tipo, ()) if item.id == opcao_id), None)


def limpar(campos: Campos, enviados: Mapping[str, str]) -> dict[str, str]:
    """Só o que a opção pede, conferido campo a campo."""
    valores = {}
    for campo in campos:
        valor = str(enviados.get(campo.nome) or "").strip()
        if not valor:
            if not campo.opcional:
                raise OrdemInvalida(f"Preencha: {campo.rotulo}.")
            continue
        if campo.tipo == "escolha" and valor not in campo.opcoes:
            raise OrdemInvalida(f"Escolha inválida em {campo.rotulo}.")
        if campo.tipo == "numero":
            if not valor.isdecimal() or not campo.minimo <= int(valor) <= campo.maximo:
                raise OrdemInvalida(
                    f"{campo.rotulo}: use um número entre {campo.minimo} e {campo.maximo}."
                )
            valor = str(int(valor))
        valores[campo.nome] = valor
    return valores


def emitir(
    contexto: Contexto, turno: int, instalacao: Instalacao, opcao_id: str,
    enviados: Mapping[str, str], *, custo_pc: int | None = None, dias: int | None = None,
) -> Trabalho:  # fmt: skip
    """Começa o trabalho. `custo_pc` e `dias` valem no lugar dos do livro, se vierem."""
    opcao = achar_opcao(instalacao, opcao_id)
    if opcao is None:
        raise OrdemInvalida(f"{instalacao.nome} não faz isso.")
    if instalacao.trabalho:
        raise OrdemInvalida(f"{instalacao.nome} ainda está ocupada: {instalacao.trabalho.nome}.")
    if instalacao.fora_ate >= turno:
        raise OrdemInvalida(f"{instalacao.nome} está fora de uso neste turno.")
    if contexto.nivel < opcao.nivel:
        raise OrdemInvalida(f"{opcao.nome} pede nível {opcao.nivel}.")
    valores = limpar(opcao.abrir_campos(contexto, instalacao), enviados)
    orcamento = opcao.orcar(Pedido(contexto, instalacao, valores))
    prazo = orcamento.dias if dias is None else dias
    instalacao.trabalho = Trabalho(
        opcao.id, opcao.nome, orcamento.detalhe, prazo, prazo,
        orcamento.custo_pc if custo_pc is None else custo_pc, valores,
    )  # fmt: skip
    return instalacao.trabalho


def trabalhar(contexto: Contexto, instalacao: Instalacao, dias: int) -> None:
    """Passa os dias e entrega o que terminou."""
    trabalho = instalacao.trabalho
    if trabalho is None:
        return
    pedido = Pedido(contexto, instalacao, trabalho.valores)
    opcao = achar_opcao(instalacao, trabalho.opcao)
    antes = trabalho.dias - trabalho.faltam
    trabalho.faltam = max(0, trabalho.faltam - dias)
    if opcao and opcao.marco:
        dia, acontecer = opcao.marco
        if antes < dia <= trabalho.dias - trabalho.faltam:
            acontecer(pedido)
    if trabalho.faltam:
        return
    instalacao.trabalho = None
    if opcao:
        opcao.concluir(pedido)
