from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.campanha import Nome, TextoCurto, TextoLongo
from app.schemas.personagem import Chave

CategoriaDeItem = Literal[
    "Anel", "Arma", "Armadura", "Cajado", "Cetro", "Item maravilhoso", "Pergaminho", "Poção",
    "Varinha",
]  # fmt: skip
Raridade = Literal["Comum", "Incomum", "Raro", "Muito raro", "Lendário", "Artefato"]


class ItemMagicoLista(BaseModel):
    chave: str
    nome: str
    pagina: int
    categoria: str
    subtipo: str | None
    raridades: list[str]
    raridade_texto: str
    sintonizacao: bool
    sintonizacao_requisito: str | None
    cargas: bool
    amaldicoado: bool
    consumivel: bool
    rejeitado: bool


class ItemProprioDados(BaseModel):
    """Os campos que o Livro do Mestre descreve para um item mágico (p. 216 a 227)."""

    model_config = ConfigDict(extra="forbid")

    categoria: CategoriaDeItem = "Item maravilhoso"
    raridade: Raridade = "Comum"
    sintonizacao: bool = False
    sintonizacao_requisito: TextoCurto = ""
    cargas: Annotated[int, Field(ge=0, le=1_000)] = 0
    recarga: TextoCurto = ""
    maldicao: TextoLongo = ""
    descricao: TextoLongo = ""


class ItemProprioGravar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: Nome
    dados: ItemProprioDados
    derivado_de: Chave | None = None


class ItemProprio(ItemProprioGravar):
    id: str
    derivado_de_nome: str | None
    atualizado_em: datetime
    excluido_em: datetime | None


class EntregarItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    personagem_id: Chave
