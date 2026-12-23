"""Bastiões: instalações, custos e requisitos. Livro do Mestre, p. 333 a 352.

As tabelas deste arquivo são conferidas com o livro em tests/test_motor_com_livro.py.
"""

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field

from app.rules_engine.base import Ref, normalizar
from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.tipos import Calculo

NIVEL_MINIMO = 5  # p. 333
DIAS_DO_TURNO = 7  # p. 333
# p. 335: quadrados de 1,5 metro.
AREA = {"Apertado": 4, "Espaçoso": 16, "Vasto": 36}
ESPACOS = tuple(AREA)
BASICAS = ("Cozinha", "Depósito", "Jardim", "Quarto", "Sala de jantar", "Salão")
# p. 335: espaço, custo em PO e dias.
CONSTRUIR = {"Apertado": (500, 20), "Espaçoso": (1_000, 45), "Vasto": (3_000, 125)}
# p. 335: espaço de partida, custo em PO e dias.
AMPLIAR = {"Apertado": (500, 25), "Espaçoso": (2_000, 80)}
# p. 335: nível do personagem e total de instalações especiais.
ESPECIAIS_POR_NIVEL = ((5, 2), (9, 4), (13, 5), (17, 6))
# p. 334: custo em PO e dias de cada quadrado de muralha.
MURALHA = (250, 10)
# Custo em PO e contratados a mais ao ampliar. As demais instalações não falam em ampliação.
AMPLIAR_ESPECIAL = {
    "arquivo": (2_000, 0), "estabulo": (2_000, 0), "jardim": (2_000, 1), "oficina": (2_000, 2),
    "quartel": (2_000, 0), "taverna": (2_000, 3),
}  # fmt: skip
REPETIVEIS = {"area-de-treinamento", "estabulo", "jardim", "quartel"}
VAGAS_NO_QUARTEL = (12, 25)  # p. 343: comum e vasto.

JARDINS = ("Canteiro de ervas", "Decorativo", "Horta de alimentos", "Horto de venenos")
GUILDAS = (
    "Guilda dos Aventureiros", "Guilda dos Cervejeiros", "Guilda dos Confeiteiros",
    "Guilda dos Construtores Navais", "Guilda dos Ladrões", "Guilda dos Pedreiros",
)  # fmt: skip


@dataclass(frozen=True)
class Preparo:
    """O que se escolhe ao receber a instalação, e quantas escolhas ela aceita."""

    rotulo: str
    opcoes: tuple[str, ...]
    quantas: int = 1
    ampliada: int = 1


PREPARO = {
    "area-de-treinamento": Preparo("Treinador", (
        "Especialista em armas", "Especialista em batalha", "Especialista em combate desarmado",
        "Especialista em ferramentas", "Especialista em perícias",
    )),
    "arquivo": Preparo("Livro de referência", (
        "A Antiga Fé e Outras Religiões", "As Crônicas de Cronepsis",
        "Códex Arcano Prestativo de Bigby", "Investigações dos Inquisitivos",
        "Reflexões Materiais Sobre a Natureza do Mundo",
    ), 1, 3),
    "jardim": Preparo("Tipo de jardim", JARDINS, 1, 2),
    "oficina": Preparo("Ferramentas de artesão", (
        "Ferramentas de carpinteiro", "Ferramentas de coureiro", "Ferramentas de entalhador",
        "Ferramentas de funileiro", "Ferramentas de joalheiro", "Ferramentas de oleiro",
        "Ferramentas de pedreiro", "Ferramentas de pintor", "Ferramentas de sapateiro",
        "Ferramentas de soprador de vidro", "Ferramentas de tecelão",
    ), 6, 9),
    "sede-de-guilda": Preparo("Guilda", GUILDAS),
    "taverna": Preparo("Especial do dia", (
        "Beijo da Rainha Aranha", "Fardo de Bigby", "Mistura Forte", "Reforço Positivo",
        "Serenata ao Luar",
    ), 1, 2),
}  # fmt: skip


@dataclass
class Trabalho:
    """Ordem em andamento. Uma instalação faz uma de cada vez."""

    opcao: str
    nome: str
    detalhe: str
    dias: int
    faltam: int
    custo_pc: int
    valores: dict[str, str] = field(default_factory=dict)


@dataclass
class Instalacao:
    id: str
    nome: str
    # Vazia nas instalações básicas.
    chave: str | None
    espaco: str
    contratados: int = 0
    ampliada: bool = False
    # Fora de uso até o fim do turno deste número.
    fora_ate: int = 0
    # Arsenal abastecido.
    abastecido: bool = False
    preparo: list[str] = field(default_factory=list)
    trabalho: Trabalho | None = None
    notas: str = ""

    @property
    def tipo(self) -> str:
        return self.chave.rsplit(":", 1)[1] if self.chave else ""


@dataclass
class Defensor:
    id: str
    nome: str
    # Quartel ou zoológico em que vive.
    instalacao_id: str | None = None
    # Uma criatura do zoológico pode não contar como defensora.
    defende: bool = True
    tamanho: str = ""
    notas: str = ""


@dataclass
class Guardado:
    """O que está no bastião à espera de quem o reivindique."""

    id: str
    nome: str
    quantidade: int = 1
    chave: str | None = None
    notas: str = ""


@dataclass
class Obra:
    id: str
    tipo: str  # construir, ampliar ou muralha
    nome: str
    espaco: str
    dias: int
    faltam: int
    instalacao_id: str | None = None
    quadrados: int = 0


@dataclass
class Bastiao:
    instalacoes: list[Instalacao]
    obras: list[Obra] = field(default_factory=list)
    defensores: list[Defensor] = field(default_factory=list)
    guardados: list[Guardado] = field(default_factory=list)
    muralha_quadrados: int = 0
    # A pessoa diz quando a muralha cerca o bastião todo: isso depende do mapa.
    muralha_completa: bool = False
    tenentes: int = 0
    tenentes_alojados: bool = True
    exercito: int = 0
    refugiados: int = 0
    # Hóspede que defende o bastião uma vez.
    monstro_amigo: bool = False
    # Dias que o conjurador convidado ainda fica.
    conjurador_dias: int = 0
    # A próxima jogada de evento pode ser feita duas vezes.
    paz_interior: bool = False

    def achar(self, instalacao_id: str) -> Instalacao | None:
        return next((item for item in self.instalacoes if item.id == instalacao_id), None)

    def especiais(self) -> list[Instalacao]:
        return [item for item in self.instalacoes if item.chave]

    def defesa(self) -> list[Defensor]:
        return [item for item in self.defensores if item.defende]


def ref(pagina: int) -> Ref:
    return Ref("dmg", pagina)


def total_de_especiais(nivel: int) -> int:
    return max((total for minimo, total in ESPECIAIS_POR_NIVEL if nivel >= minimo), default=0)


def contratados(registro: Registro) -> int:
    """O livro escreve "2+ (veja abaixo)" na sala de guerra."""
    return int(re.match(r"\d+", registro.dados["contratados"])[0])


def atende(registro: Registro, calculo: Calculo) -> bool | None:
    """Vazio quando a pessoa precisa conferir: o motor não reconhece o pré-requisito."""
    if calculo.nivel < registro.dados["nivel"]:
        return False
    texto = normalizar(registro.dados["pre_requisito"] or "")
    if not texto:
        return True
    classes = {item.nome for item in calculo.classes}
    # Livro do Jogador: o parágrafo "Foco de Conjuração" de cada classe. O instrumento musical do
    # Bardo é uma ferramenta (p. 221).
    arcano = classes & {"Bardo", "Bruxo", "Feiticeiro", "Mago"} or any(
        item.nivel >= 3 and item.subclasse in ("Cavaleiro Místico", "Trapaceiro Arcano")
        for item in calculo.classes
    )
    sagrado = classes & {"Clérigo", "Druida", "Guardião", "Paladino"}
    if "simbolo sagrado" in texto:
        return bool(sagrado)
    if "foco arcano" in texto:
        return bool(arcano)
    if "foco de conjuracao" in texto:
        return bool(arcano or sagrado)
    if "especializacao" in texto:
        return any(item.grau == "especialista" for item in calculo.pericias)
    if "estilo de luta" in texto:
        return any(
            item.nome.startswith(("Estilo de Luta", "Defesa sem Armadura"))
            for item in calculo.caracteristicas
        )
    return None


def conferir(bastiao: Bastiao, calculo: Calculo, catalogo: Catalogo) -> list[str]:
    """Avisos. Nada é bloqueado: o Mestre pode ter combinado outra coisa."""
    avisos = []
    if calculo.nivel < NIVEL_MINIMO:
        avisos.append(f"Bastiões são obtidos no nível {NIVEL_MINIMO} (p. 333).")
    total, usadas = total_de_especiais(calculo.nivel), len(bastiao.especiais())
    if usadas > total:
        avisos.append(
            f"São {usadas} instalações especiais. No nível {calculo.nivel}, o total é {total} "
            "(p. 335)."
        )
    for tipo, vezes in Counter(item.tipo for item in bastiao.especiais()).items():
        if vezes > 1 and tipo not in REPETIVEIS:
            nome = next(item.nome for item in bastiao.especiais() if item.tipo == tipo)
            avisos.append(f"Só pode haver uma instalação do tipo {nome} (p. 335).")
    for item in bastiao.especiais():
        registro = catalogo.abrir(item.chave, "instalacao_bastiao")
        if registro is None:
            avisos.append(f"{item.nome} não está nos livros importados.")
            continue
        if atende(registro, calculo) is False:
            requisito = registro.dados["pre_requisito"]
            avisos.append(
                f"{registro.nome} pede nível {registro.dados['nivel']}"
                + (f" e {requisito[0].lower()}{requisito[1:].rstrip('.')}" if requisito else "")
                + f" (p. {registro.ref.pagina})."
            )
        elif falta := _falta_preparo(item):
            avisos.append(f"{item.nome}: {falta}")
    for item in bastiao.instalacoes:
        dentro = sum(d.instalacao_id == item.id for d in bastiao.defensores)
        if item.tipo == "quartel" and dentro > vagas(item):
            avisos.append(f"{item.nome} abriga {dentro}, e cabem {vagas(item)} (p. 343).")
    return avisos


def _falta_preparo(item: Instalacao) -> str | None:
    preparo = PREPARO.get(item.tipo)
    if preparo is None:
        return None
    quantas = preparo.ampliada if item.ampliada else preparo.quantas
    if len(item.preparo) == quantas:
        return None
    return f"{preparo.rotulo.lower()}, {len(item.preparo)} de {quantas}."


def vagas(quartel: Instalacao) -> int:
    return VAGAS_NO_QUARTEL[quartel.ampliada]


def alojados(bastiao: Bastiao, instalacao: Instalacao) -> list[Defensor]:
    return [item for item in bastiao.defensores if item.instalacao_id == instalacao.id]


def abrir_especial(id: str, registro: Registro) -> Instalacao:
    nome = registro.nome
    return Instalacao(id, nome, registro.chave, registro.dados["espaco"], contratados(registro))


def mover_obras(bastiao: Bastiao, dias: int, novo_id) -> list[str]:
    """As obras andam mesmo sem o personagem no bastião (p. 335)."""
    prontas = []
    for obra in list(bastiao.obras):
        obra.faltam -= dias
        if obra.faltam > 0:
            continue
        bastiao.obras.remove(obra)
        if obra.tipo == "muralha":
            bastiao.muralha_quadrados += obra.quadrados
            prontas.append(f"Muralha: mais {obra.quadrados} quadrados prontos.")
        elif obra.tipo == "construir":
            bastiao.instalacoes.append(Instalacao(novo_id(), obra.nome, None, obra.espaco))
            prontas.append(f"{obra.nome}: construção pronta.")
        elif (item := bastiao.achar(obra.instalacao_id or "")) is not None:
            item.espaco = obra.espaco
            prontas.append(f"{obra.nome}: agora o espaço é {obra.espaco.lower()}.")
    return prontas


def orcar_obra(tipo: str, espaco: str, quadrados: int) -> tuple[int, int] | None:
    """Custo em PO e dias. Em "ampliar", `espaco` é o atual."""
    if tipo == "muralha":
        custo, dias = MURALHA
        return custo * quadrados, dias * quadrados
    tabela: Mapping[str, tuple[int, int]] = CONSTRUIR if tipo == "construir" else AMPLIAR
    return tabela.get(espaco)
