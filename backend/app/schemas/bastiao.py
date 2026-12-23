from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.rules_engine.base import Ref
from app.rules_engine.bastiao import Bastiao as Estado
from app.rules_engine.bastiao import Defensor, Guardado
from app.rules_engine.eventos_bastiao import Evento
from app.rules_engine.ordens import CampoDaOrdem
from app.schemas.campanha import Nome, TextoCurto, TextoLongo
from app.schemas.personagem import Chave

Espaco = Literal["Apertado", "Espaçoso", "Vasto"]
Cobre = Annotated[int, Field(ge=0, le=1_000_000_000)]
Dias = Annotated[int, Field(ge=1, le=365)]
Contagem = Annotated[int, Field(ge=0, le=100_000)]


class _Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NovaBasica(_Pedido):
    nome: Nome
    espaco: Espaco


class BastiaoCriar(_Pedido):
    personagem_id: Chave
    nome: Nome
    # p. 335: duas básicas gratuitas, uma apertada e uma espaçosa.
    basicas: Annotated[list[NovaBasica], Field(max_length=2)] = []
    especiais: Annotated[list[Chave], Field(max_length=6)] = []


class BastiaoEditar(_Pedido):
    """Campos ausentes não são alterados. Serve para acertar à mão o que a mesa combinou."""

    nome: Nome | None = None
    descricao: TextoLongo | None = None
    defensores: Annotated[list[Defensor], Field(max_length=500)] | None = None
    guardados: Annotated[list[Guardado], Field(max_length=1_000)] | None = None
    muralha_quadrados: Contagem | None = None
    muralha_completa: bool | None = None
    tenentes: Annotated[int, Field(ge=0, le=10)] | None = None
    tenentes_alojados: bool | None = None
    exercito: Contagem | None = None
    refugiados: Contagem | None = None
    monstro_amigo: bool | None = None
    conjurador_dias: Annotated[int, Field(ge=0, le=365)] | None = None


class InstalacaoNova(_Pedido):
    """Sem chave é básica. As básicas podem ser construídas ou entrar já prontas."""

    chave: Chave | None = None
    nome: Nome | None = None
    espaco: Espaco = "Apertado"
    construir: bool = False
    descontar: bool = True


class InstalacaoEditar(_Pedido):
    nome: Nome | None = None
    contratados: Annotated[int, Field(ge=0, le=1_000)] | None = None
    preparo: Annotated[list[TextoCurto], Field(max_length=12)] | None = None
    notas: TextoLongo | None = None
    abastecido: bool | None = None


class Ampliar(_Pedido):
    descontar: bool = True


class NovaMuralha(_Pedido):
    quadrados: Annotated[int, Field(ge=1, le=1_000)]
    descontar: bool = True


class OrdemNova(_Pedido):
    instalacao_id: Chave
    opcao: Chave
    valores: dict[Chave, Annotated[str, StringConstraints(max_length=400)]] = {}
    # Combinados com o Mestre. Vazios usam o livro.
    custo_pc: Cobre | None = None
    dias: Dias | None = None


class TurnoNovo(_Pedido):
    dias: Dias = 7
    # "ordens": ordens às instalações. "zelar": dada pelo personagem. "ausente": ninguém ordenou.
    modo: Literal["ordens", "zelar", "ausente"] = "ordens"
    ordens: Annotated[list[OrdemNova], Field(max_length=50)] = []
    trabalhos_continuam: bool = False
    # Quando a mesa joga o d100 do evento.
    evento_d100: Annotated[int, Field(ge=1, le=100)] | None = None
    descontar: bool = True


class ResponderEvento(_Pedido):
    resposta: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
    descontar: bool = True


class NotasDoTurno(_Pedido):
    notas: TextoLongo


class OrdemDada(BaseModel):
    instalacao: str
    nome: str
    detalhe: str
    dias: int
    custo_pc: int


class ResultadoDoTurno(BaseModel):
    instalacao: str
    textos: list[str]


class TurnoDetalhe(BaseModel):
    id: str
    numero: int
    dias: int
    zelar: bool
    ausente: bool
    ordens: list[OrdemDada]
    resultados: list[ResultadoDoTurno]
    eventos: list[Evento]
    custo_pc: int
    renda_pc: int
    notas: str
    criado_em: datetime


class OpcaoDeOrdem(BaseModel):
    id: str
    nome: str
    ordem: str
    nivel: int
    aviso: str
    campos: list[CampoDaOrdem]


class PreparoDaInstalacao(BaseModel):
    rotulo: str
    opcoes: list[str]
    quantas: int


class Funcao(BaseModel):
    """O que se pode fazer com uma instalação especial agora."""

    instalacao_id: str
    ref: Ref | None
    fora_de_uso: bool
    opcoes: list[OpcaoDeOrdem]
    preparo: PreparoDaInstalacao | None
    ampliar_pc: int | None


class InstalacaoDisponivel(BaseModel):
    chave: str
    nome: str
    nivel: int
    espaco: str
    contratados: int
    ordem: str
    pre_requisito: str | None
    atende: bool | None = Field(description="Vazio quando a pessoa precisa conferir.")
    repetivel: bool
    ref: Ref


class BastiaoResumo(BaseModel):
    id: str
    nome: str
    personagem_id: str
    personagem: str
    nivel: int
    especiais: int
    defensores: int
    turnos: int
    evento_pendente: bool
    excluido_em: datetime | None


class BastiaoDetalhe(BastiaoResumo):
    descricao: str
    estado: Estado
    moedas_pc: int
    total_de_especiais: int
    avisos: list[str]
    funcoes: list[Funcao]
    disponiveis: list[InstalacaoDisponivel]
    historico: list[TurnoDetalhe]


class Reivindicar(_Pedido):
    quantidade: Annotated[int, Field(ge=1, le=100_000)] = 1
