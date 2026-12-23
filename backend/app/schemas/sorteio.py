from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.rules_engine.base import Ref
from app.rules_engine.sorteio import Jogada
from app.rules_engine.tesouro import Dinheiro

Tema = Literal["Arcanos", "Bélicos", "Utilitários", "Religiosos"]
CampoPnj = Literal["nome", "aparencia", "personalidade", "segredo", "atitude"]
Alinhamento = Literal[
    "Ordeiro e Bom", "Neutro e Bom", "Caótico e Bom", "Ordeiro e Neutro", "Neutro",
    "Caótico e Neutro", "Ordeiro e Mau", "Neutro e Mau", "Caótico e Mau",
]  # fmt: skip


class TabelaResumo(BaseModel):
    id: str
    titulo: str
    secao: str
    dado: str
    colunas: list[str]
    ref: Ref


class LinhaTabela(BaseModel):
    faixa: str
    celulas: list[str]


class TabelaDetalhe(TabelaResumo):
    linhas: list[LinhaTabela]


class Sortear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tabela: str
    modificador: Annotated[int, Field(ge=-50, le=50)] = 0
    # Joga de novo para cada coluna, como em nome e sobrenome.
    por_coluna: bool = False


class ResultadoSorteio(BaseModel):
    coluna: str
    texto: str
    dado: str
    valor: int
    modificador: int = 0


class Sorteio(BaseModel):
    tabela: TabelaResumo
    resultados: list[ResultadoSorteio]


class GerarPnj(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alinhamento: Alinhamento | None = None
    # Só estes campos, para jogar um de novo.
    campos: list[CampoPnj] = ["nome", "aparencia", "personalidade", "segredo", "atitude"]


class SugestaoPnj(BaseModel):
    campo: CampoPnj
    rotulo: str
    texto: str
    fontes: list[TabelaResumo]


class PnjGerado(BaseModel):
    alinhamento: Alinhamento
    # O livro não tem tabela de alinhamento: quando não é escolhido, qualquer um pode sair.
    alinhamento_sorteado: bool
    sugestoes: list[SugestaoPnj]


class Gerar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["aventura", "assentamento", "taverna", "masmorra"]
    # Aventura: nível dos personagens.
    nivel: Annotated[int, Field(ge=1, le=20)] = 1
    # Assentamento. Vazio, o aplicativo sorteia.
    tamanho: Literal["Aldeia", "Vila", "Cidade"] | None = None
    # Lojas do assentamento ou áreas da masmorra.
    quantos: Annotated[int, Field(ge=1, le=12)] = 4
    # Só estes campos, para jogar um de novo.
    campos: Annotated[list[Annotated[str, Field(max_length=20)]], Field(max_length=30)] | None = (
        None
    )


class Sugestao(BaseModel):
    campo: str
    rotulo: str
    texto: str
    ref: Ref
    # O que não veio da tabela citada.
    nota: str = ""


class Gerado(BaseModel):
    tipo: str
    sugestoes: list[Sugestao]


class GerarTesouro(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["individual", "covil"]
    nd: Annotated[int, Field(ge=0, le=30)]
    criaturas: Annotated[int, Field(ge=1, le=100)] = 1
    media: bool = False
    # Só para o covil: raridade pelo nível dos personagens, e o tema do monstro.
    nivel: Annotated[int, Field(ge=1, le=20)] = 1
    tema: Tema | None = None


class ItemSorteado(BaseModel):
    texto: str
    chave: str | None
    raridade: str
    raridade_d100: int
    tema: str
    # Vazio quando o tema foi escolhido.
    tema_d4: int | None
    item_d100: int
    # Valor da raridade em PO, sem o item comum que ele incorpora. Consumíveis valem metade.
    valor_po: int


class Tesouro(BaseModel):
    dinheiro: Dinheiro
    quantos_itens: Jogada | None
    itens: list[ItemSorteado]
    refs: list[Ref]


class FaixaDano(BaseModel):
    minimo: int
    maximo: int
    superficial: str
    mortal: str


class CdTipica(BaseModel):
    tarefa: str
    cd: int


class Improviso(BaseModel):
    cds: list[CdTipica]
    dano: list[FaixaDano]
    ref_cd: Ref
    ref_dano: Ref
