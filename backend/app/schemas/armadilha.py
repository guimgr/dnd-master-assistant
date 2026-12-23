from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.rules_engine.armadilha import Medida
from app.rules_engine.base import Ref
from app.schemas.campanha import Nome, TextoCurto, TextoLongo
from app.schemas.personagem import Chave

Tipo = Literal["armadilha", "perigo", "veneno", "contagio"]
Nivel = Annotated[int, Field(ge=1, le=20)]
Atributo = Literal["", "Força", "Destreza", "Constituição", "Inteligência", "Sabedoria", "Carisma"]
Expressao = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, pattern=r"^$|^\d{0,3}d\d{1,3}( ?[+−-] ?\d{1,3})?$"
    ),
]


class Gravidade(BaseModel):
    gravidade: Literal["incômoda", "mortal"]
    nivel_minimo: Nivel
    nivel_maximo: Nivel


class PerigoDoLivro(BaseModel):
    chave: str
    nome: str
    tipo: Tipo
    ref: Ref
    gravidades: list[Gravidade] = []
    # Gatilho da armadilha, ou tipo e preço do veneno.
    detalhe: str = ""


class PerigosLista(BaseModel):
    itens: list[PerigoDoLivro]
    construir: list[Medida]
    ref_construir: Ref


class ArmadilhaDados(BaseModel):
    """As partes de uma armadilha (p. 52) e os números da tabela da p. 55."""

    model_config = ConfigDict(extra="forbid")

    gravidade: Literal["incômoda", "mortal"] = "incômoda"
    nivel_minimo: Nivel = 1
    nivel_maximo: Nivel = 4
    gatilho: TextoLongo = ""
    duracao: TextoCurto = "Instantânea"
    # "salvaguarda", "ataque" ou "nenhum"
    resolucao: Literal["salvaguarda", "ataque", "nenhum"] = "salvaguarda"
    atributo: Atributo = "Destreza"
    cd: Annotated[int, Field(ge=0, le=30)] = 10
    ataque: Annotated[int, Field(ge=-5, le=20)] = 4
    dano: Expressao = ""
    tipo_dano: TextoCurto = ""
    metade: bool = True
    efeito: TextoLongo = ""
    detectar: TextoLongo = ""


class ArmadilhaGravar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: Nome
    dados: ArmadilhaDados
    derivado_de: Chave | None = None


class ArmadilhaPropria(ArmadilhaGravar):
    id: str
    derivado_de_nome: str | None
    atualizado_em: datetime
    excluido_em: datetime | None
