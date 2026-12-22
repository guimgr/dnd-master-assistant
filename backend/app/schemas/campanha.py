from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

Nome = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
TextoCurto = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
TextoLongo = Annotated[str, StringConstraints(max_length=100_000)]


class CampanhaCriar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: Nome
    descricao: TextoLongo = ""
    cenario: TextoCurto = ""
    notas_mestre: TextoLongo = ""


class CampanhaEditar(BaseModel):
    """Campos ausentes não são alterados."""

    model_config = ConfigDict(extra="forbid")

    nome: Nome = ""
    descricao: TextoLongo = ""
    cenario: TextoCurto = ""
    notas_mestre: TextoLongo = ""


class CampanhaResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nome: str
    descricao: str
    cenario: str
    criado_em: datetime
    atualizado_em: datetime
    excluido_em: datetime | None


class CampanhaDetalhe(CampanhaResumo):
    notas_mestre: str
