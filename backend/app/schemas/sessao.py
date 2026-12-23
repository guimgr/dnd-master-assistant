from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.campanha import Nome, TextoCurto, TextoLongo
from app.schemas.entidade import Chave, Visibilidade

Linha = Annotated[str, StringConstraints(max_length=10_000)]
Data = Annotated[str, StringConstraints(pattern=r"^(\d{4}-\d{2}-\d{2})?$")]
SituacaoSessao = Literal["planejada", "realizada"]


class _Parte(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Chave


class Cena(_Parte):
    titulo: TextoCurto = ""
    # Os três tipos de encontro e as chances de ser jogado são do Livro do Mestre, p. 8.
    tipo: Literal["", "combate", "social", "exploracao"] = ""
    chance: Literal["certo", "possivel", "improvavel"] = "certo"
    texto: Linha = ""
    combate_id: Chave | None = None
    feita: bool = False


class ItemMarcavel(_Parte):
    """Uma pista (revelada ou não) ou uma recompensa (entregue ou não)."""

    texto: Linha = ""
    feito: bool = False


class Anotacao(_Parte):
    texto: Linha
    em: datetime


class SessaoDados(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objetivos: TextoLongo = ""
    cenas: Annotated[list[Cena], Field(max_length=100)] = []
    pistas: Annotated[list[ItemMarcavel], Field(max_length=200)] = []
    recompensas: Annotated[list[ItemMarcavel], Field(max_length=200)] = []
    registro: Annotated[list[Anotacao], Field(max_length=1000)] = []


class SessaoCriar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campanha_id: Chave
    titulo: Nome | Literal[""] = ""
    data: Data = ""


class SessaoEditar(SessaoDados):
    """Campos ausentes não são alterados. Uma lista enviada substitui a anterior."""

    titulo: TextoCurto = ""
    data: Data = ""
    situacao: SituacaoSessao = "planejada"
    resumo: TextoLongo = ""
    notas_mestre: TextoLongo = ""
    visibilidade: Visibilidade = "mestre"


class SessaoResumo(BaseModel):
    id: str
    campanha_id: str
    campanha: str
    numero: int
    titulo: str
    data: str
    situacao: SituacaoSessao
    visibilidade: Visibilidade
    criado_em: datetime
    atualizado_em: datetime
    excluido_em: datetime | None


class SessaoDetalhe(SessaoResumo):
    dados: SessaoDados
    resumo: str
    notas_mestre: str
    # Recapitulação da sessão anterior, para abrir o jogo. Livro do Mestre, p. 9.
    anterior: str
