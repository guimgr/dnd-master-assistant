from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.rules_engine.base import Ref
from app.rules_engine.calendario import Calendario, Data, Marco
from app.schemas.campanha import Nome, TextoCurto, TextoLongo
from app.schemas.personagem import Chave

Ano = Annotated[int, Field(ge=0, le=99_999)]
Ciclo = Annotated[int, Field(ge=2, le=10_000)]


class _Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DataPedida(_Pedido):
    ano: Ano
    periodo: Annotated[int, Field(ge=0, le=59)]
    numero: Annotated[int, Field(ge=1, le=400)]


class CalendarioCriar(_Pedido):
    modelo: Literal["greyhawk", "comum"]
    ano: Ano = 1


class PeriodoPedido(_Pedido):
    nome: Nome
    dias: Annotated[int, Field(ge=1, le=400)]
    festival: bool = False


class EstacaoPedida(_Pedido):
    nome: Nome
    periodo: Annotated[int, Field(ge=0, le=59)]
    dia: Annotated[int, Field(ge=1, le=400)] = 1


class LuaPedida(_Pedido):
    nome: Nome
    ciclo: Ciclo
    cheia: DataPedida | None = None


class Estrutura(_Pedido):
    """O calendário inteiro, como a mesa quer. As datas marcadas continuam."""

    nome: Nome
    periodos: Annotated[list[PeriodoPedido], Field(min_length=1, max_length=60)]
    semana: Annotated[list[Nome], Field(max_length=30)]
    estacoes: Annotated[list[EstacaoPedida], Field(max_length=20)] = []
    luas: Annotated[list[LuaPedida], Field(max_length=10)] = []

    @model_validator(mode="after")
    def _seasons_exist(self):
        if all(periodo.festival for periodo in self.periodos):
            raise ValueError("O ano precisa de um mês.")
        for item in self.estacoes:
            if item.periodo >= len(self.periodos):
                raise ValueError(f"A estação {item.nome} começa em um mês que não existe.")
        return self


class CalendarioEditar(_Pedido):
    """Campos ausentes não são alterados."""

    hoje: DataPedida | None = None
    visivel: bool | None = None


class Avancar(_Pedido):
    # Negativo volta no tempo, para corrigir um engano.
    dias: Annotated[int, Field(ge=-36_500, le=36_500)]
    motivo: TextoCurto = ""


class MarcoPedido(_Pedido):
    titulo: Nome
    data: DataPedida
    duracao: Annotated[int, Field(ge=1, le=400)] = 1
    repete: Literal["nunca", "ano", "dias"] = "nunca"
    # Só em "dias".
    a_cada: Annotated[int, Field(ge=0, le=36_500)] = 0
    notas: TextoLongo = ""
    visivel: bool = False
    entidade_id: Chave | None = None

    @model_validator(mode="after")
    def _needs_interval(self):
        if self.repete == "dias" and not self.a_cada:
            raise ValueError("Diga a cada quantos dias isto se repete.")
        return self


class FaseDaLua(BaseModel):
    nome: str
    # Vazia enquanto a mesa não disser um dia de lua cheia.
    fase: str | None


class DiaVisto(BaseModel):
    dia: int
    data: Data
    texto: str
    semana: str | None
    estacao: str | None
    luas: list[FaseDaLua]


class DiaDoMes(BaseModel):
    dia: int
    numero: int
    marcos: list[str]
    # Luas que ficam cheias ou novas neste dia.
    luas: list[FaseDaLua]


class MesVisto(BaseModel):
    ano: int
    periodo: int
    nome: str
    festival: bool
    # Posição do primeiro dia na semana. Vazia em festival.
    comeca_em: int | None
    dias: list[DiaDoMes]


class Ocorrencia(BaseModel):
    marco_id: str
    titulo: str
    dia: int
    texto: str
    # Dias até começar. Negativo quando já começou e ainda dura.
    faltam: int


class MarcoVisto(BaseModel):
    marco: Marco
    data: Data
    texto: str
    # O PNJ, lugar ou evento ligado, se não está na lixeira.
    entidade: str | None


class PassagemVista(BaseModel):
    texto: str
    dias: int
    motivo: str


class CalendarioDetalhe(BaseModel):
    campanha_id: str
    calendario: Calendario
    hoje: DiaVisto
    mes: MesVisto
    marcos: list[MarcoVisto]
    proximos: list[Ocorrencia]
    # O que começou na última passagem de tempo pedida agora.
    aconteceu: list[Ocorrencia]
    registro: list[PassagemVista]
    # Datas de lua cheia informadas, na ordem das luas.
    luas_cheias: list[Data | None]
    ref: Ref


class CalendarioVisivel(BaseModel):
    """Para os jogadores. A data só vem quando o mestre a mostra."""

    hoje: str | None
    estacao: str | None
    marcos: list[str]
