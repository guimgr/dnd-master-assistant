from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.rules_engine.base import Ref
from app.rules_engine.batalha import Batalha
from app.rules_engine.encontro import Dificuldade
from app.rules_engine.tatica import Lembrete
from app.schemas.campanha import Nome, TextoCurto
from app.schemas.personagem import Chave, Modelo

Id = Annotated[str, StringConstraints(min_length=1, max_length=80)]
Ids = Annotated[list[Id], Field(min_length=1, max_length=100)]
Pontos = Annotated[int, Field(ge=0, le=9_999)]
NivelPersonagem = Annotated[int, Field(ge=1, le=20)]
Texto = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4_000)]
Lado = Literal["grupo", "inimigos"]
TipoDano = Literal[
    "Ácido", "Contundente", "Cortante", "Elétrico", "Energético", "Gélido", "Ígneo", "Necrótico",
    "Perfurante", "Psíquico", "Radiante", "Trovejante", "Venenoso",
]  # fmt: skip
Defesas = Annotated[list[Nome], Field(max_length=40)]


class ContadorDados(Modelo):
    nome: Nome
    total: Annotated[int, Field(ge=1, le=99)]
    gasto: Annotated[int, Field(ge=0, le=99)] = 0
    volta: Literal["manual", "turno"] = "manual"


class AcaoDados(Modelo):
    nome: Nome
    texto: Texto = ""
    secao: Nome = "Ações"


Contadores = Annotated[list[ContadorDados], Field(max_length=30)]


class CriaturaDados(Modelo):
    """O que a pessoa digita de uma criatura. Serve também para quem luta ao lado do grupo."""

    nome: Nome
    classe_armadura: Annotated[int, Field(ge=1, le=50)] = 10
    pv_maximo: Annotated[int, Field(ge=1, le=9_999)]
    bonus_iniciativa: Annotated[int, Field(ge=-10, le=40)] = 0
    xp: Annotated[int, Field(ge=0, le=1_000_000)] = 0
    nivel_desafio: Annotated[str, StringConstraints(pattern=r"^(|\d{1,2}|1/[248])$")] = ""
    deslocamento: TextoCurto = ""
    resistencias: Defesas = []
    vulnerabilidades: Defesas = []
    imunidades: Defesas = []
    contadores: Contadores = []
    acoes: Annotated[list[AcaoDados], Field(max_length=60)] = []
    # Atributos, sentidos e o que mais a pessoa quiser ter à mão.
    detalhes: Texto = ""


class CriaturaDetalhe(BaseModel):
    """Do livro quando tem `ref`; da pessoa quando não tem."""

    chave: str
    ref: Ref | None
    dados: CriaturaDados
    excluido_em: datetime | None = None


class MonstroLista(BaseModel):
    """Uma linha do Bestiário."""

    chave: str
    nome: str
    ref: Ref
    descricao: str
    tipo: str
    tamanhos: list[str]
    nivel_desafio: str | None
    xp: int | None
    classe_armadura: str
    pontos_vida: str
    habitats: list[str]
    tesouro: str
    lendaria: bool
    rejeitado: bool


# Eventos


class CriaturaNoCombate(Modelo):
    chave: Chave
    quantidade: Annotated[int, Field(ge=1, le=50)] = 1
    lado: Lado = "inimigos"


class AvulsoNoCombate(Modelo):
    """Alguém que só existe neste combate."""

    dados: CriaturaDados
    quantidade: Annotated[int, Field(ge=1, le=50)] = 1
    lado: Lado = "inimigos"
    nivel: NivelPersonagem | None = None


class Adicionar(Modelo):
    tipo: Literal["adicionar"]
    personagens: Annotated[list[Id], Field(max_length=30)] = []
    criaturas: Annotated[list[CriaturaNoCombate], Field(max_length=30)] = []
    avulsos: Annotated[list[AvulsoNoCombate], Field(max_length=30)] = []


class Remover(Modelo):
    tipo: Literal["remover"]
    id: Id


class CamposDoCombatente(Modelo):
    """Só entram os campos enviados."""

    nome: Nome = ""
    lado: Lado = "inimigos"
    nivel: NivelPersonagem | None = None
    pv_maximo: Annotated[int, Field(ge=1, le=9_999)] = 1
    pv_atual: Pontos = 0
    classe_armadura: Annotated[int, Field(ge=1, le=50)] = 10
    bonus_iniciativa: Annotated[int, Field(ge=-10, le=40)] = 0
    xp: Annotated[int, Field(ge=0, le=1_000_000)] = 0
    cai_inconsciente: bool = False
    resistencias: Defesas = []
    vulnerabilidades: Defesas = []
    imunidades: Defesas = []
    contadores: Contadores = []
    notas: Texto = ""


class Editar(Modelo):
    tipo: Literal["editar"]
    id: Id
    campos: CamposDoCombatente


class Iniciativa(Modelo):
    tipo: Literal["iniciativa"]
    valores: Annotated[
        dict[Id, Annotated[int, Field(ge=-20, le=99)]], Field(min_length=1, max_length=100)
    ]


class Desempatar(Modelo):
    tipo: Literal["desempatar"]
    id: Id
    para: Literal["antes", "depois"]


class Comecar(Modelo):
    tipo: Literal["comecar"]


class PassarTurno(Modelo):
    tipo: Literal["passar_turno"]


class Gastar(Modelo):
    tipo: Literal["gastar"]
    id: Id
    o_que: Literal["acao", "acao_bonus", "reacao"]
    usada: bool = True


class GastarContador(Modelo):
    tipo: Literal["contador"]
    id: Id
    nome: Nome
    gasto: Annotated[int, Field(ge=0, le=99)]


class AlvoDoDano(Modelo):
    id: Id
    metade: bool = False


class Dano(Modelo):
    tipo: Literal["dano"]
    alvos: Annotated[list[AlvoDoDano], Field(min_length=1, max_length=100)]
    valor: Pontos
    tipo_dano: TipoDano | None = None
    critico: bool = False


class Cura(Modelo):
    tipo: Literal["cura"]
    ids: Ids
    valor: Pontos


class Temporarios(Modelo):
    tipo: Literal["temporarios"]
    ids: Ids
    valor: Pontos


class SalvaguardaMorte(Modelo):
    tipo: Literal["salvaguarda_morte"]
    id: Id
    d20: Annotated[int, Field(ge=1, le=20)]


class Estabilizar(Modelo):
    tipo: Literal["estabilizar"]
    id: Id


class Vida(Modelo):
    tipo: Literal["vida"]
    id: Id
    morto: bool


class EfeitoNovo(Modelo):
    nome: Nome
    chave: Chave | None = None
    rodadas: Annotated[int, Field(ge=1, le=999)] | None = None
    momento: Literal["inicio", "fim"] = "fim"
    de: Id | None = None


class AplicarEfeito(Modelo):
    tipo: Literal["efeito"]
    ids: Ids
    efeito: EfeitoNovo


class TirarEfeito(Modelo):
    tipo: Literal["tirar_efeito"]
    id: Id
    efeito_id: Annotated[str, StringConstraints(max_length=300)]


class Exaustao(Modelo):
    tipo: Literal["exaustao"]
    id: Id
    nivel: Annotated[int, Field(ge=0, le=6)]


class Concentracao(Modelo):
    tipo: Literal["concentracao"]
    id: Id
    em: Nome | None = None


class Anotar(Modelo):
    tipo: Literal["anotar"]
    texto: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Encerrar(Modelo):
    tipo: Literal["encerrar"]


EventoNovo = Annotated[
    Adicionar | Remover | Editar | Iniciativa | Desempatar | Comecar | PassarTurno | Gastar
    | GastarContador | Dano | Cura | Temporarios | SalvaguardaMorte | Estabilizar | Vida
    | AplicarEfeito | TirarEfeito | Exaustao | Concentracao | Anotar | Encerrar,
    Field(discriminator="tipo"),
]  # fmt: skip


# Combates


class CombateCriar(Modelo):
    nome: Nome
    campanha_id: Chave | None = None


class CombateEditar(Modelo):
    """Campos ausentes não são alterados."""

    nome: Nome = ""
    campanha_id: Chave | None = None


class CombateResumo(BaseModel):
    id: str
    nome: str
    campanha_id: str | None
    campanha: str | None
    situacao: str
    rodada: int
    criado_em: datetime
    atualizado_em: datetime
    excluido_em: datetime | None


class EventoFeito(BaseModel):
    sequencia: int
    tipo: str
    linhas: list[str]
    criado_em: datetime


class CombateDetalhe(CombateResumo):
    batalha: Batalha
    dificuldade: Dificuldade
    historico: list[EventoFeito]
    # O que o último evento pede que a mesa resolva.
    avisos: list[str]
    # O que as regras mudam no turno de cada um, por combatente.
    lembretes: dict[str, list[Lembrete]]
    pode_desfazer: bool
    pode_refazer: bool


class EncontroConta(Modelo):
    niveis: Annotated[list[NivelPersonagem], Field(max_length=30)]
