from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.registros import Bloco, Categoria

Situacao = Literal["extraido", "consistente", "validado", "rejeitado"]
Decisao = Literal["validado", "rejeitado"]
Valor = str | int | bool | None
Observacao = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class LivroImportado(BaseModel):
    codigo: str
    titulo: str
    edicao: str
    origem_traducao: str
    importado_em: datetime
    registros: dict[str, int]
    problemas: list[str]
    acao: str = Field(description="O que fazer para importar melhor. Vazio se está completo.")


class Biblioteca(BaseModel):
    livros: list[LivroImportado]
    pasta_livros: str
    divergencias: int = Field(description="Registros com divergência ainda sem revisão.")


class Referencia(BaseModel):
    """Onde está no livro. A página é a impressa."""

    livro: str
    livro_titulo: str
    pagina: int


class TrechoBusca(BaseModel):
    texto: str
    destaque: bool


class ResultadoBusca(BaseModel):
    tipo: Literal["registro", "secao"]
    referencia_id: str
    titulo: str
    categoria: str
    caminho: list[str]
    referencia: Referencia
    situacao: Situacao | None
    trecho: list[TrechoBusca]


class PaginaBusca(BaseModel):
    total: int
    aproximada: bool = Field(description="Nenhum texto tem todas as palavras; mostra parciais.")
    resultados: list[ResultadoBusca]


class RegistroResumo(BaseModel):
    chave: str
    nome: str
    categoria: Categoria
    referencia: Referencia
    situacao: Situacao
    divergencias: int


class PaginaRegistros(BaseModel):
    total: int
    registros: list[RegistroResumo]


class PendenciaLida(BaseModel):
    campo: str
    valor_lido: str
    valor_esperado: str


class CorrecaoLida(BaseModel):
    campo: str
    valor_original: Valor
    valor_corrigido: Valor
    motivo: str
    atual: bool = Field(description="Falso quando o livro foi lido de novo e o valor mudou.")


class CampoEditavel(BaseModel):
    campo: str
    valor: Valor


class ItemSumario(BaseModel):
    id: int
    secao_mae_id: int | None
    titulo: str
    nivel: int
    pagina: int


class RegistroDetalhe(RegistroResumo):
    caminho: list[str]
    secao_id: int | None
    grupo: ItemSumario | None = Field(
        description="Seção do Livro dos Monstros que descreve a criatura e as parecidas com ela."
    )
    natureza: str
    conteudo: dict
    blocos: list[Bloco]
    pendencias: list[PendenciaLida]
    correcoes: list[CorrecaoLida]
    campos: list[CampoEditavel]
    observacao: str
    revisao_desatualizada: bool


class SecaoDetalhe(BaseModel):
    id: int
    titulo: str
    caminho: list[str]
    referencia: Referencia
    pagina_fim: int
    blocos: list[Bloco]
    filhas: list[ItemSumario]


class RevisaoGravar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decisao: Decisao
    observacao: Observacao = ""


class CorrecaoGravar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campo: str
    valor: Valor
    motivo: Observacao = ""
