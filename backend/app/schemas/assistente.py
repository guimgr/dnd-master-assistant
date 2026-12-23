from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.ai.perfis import PerfilId
from app.schemas.biblioteca import Referencia

NomeModelo = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern=r"^[\w.\-/]+(:[\w.\-]+)?$", max_length=120),
]
Texto = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ConfiguracaoIA(_Entrada):
    # Sem perfil, vale o recomendado para o computador.
    perfil: PerfilId | None = None
    # Outro modelo já instalado no Ollama, no lugar do modelo do perfil.
    modelo: NomeModelo | None = None


class ComputadorLido(BaseModel):
    memoria_gb: float
    video_gb: float
    placa: str


class PerfilLido(BaseModel):
    id: PerfilId
    nome: str
    descricao: str
    modelo: str | None
    download_gb: float
    instalado: bool


class EstadoIA(BaseModel):
    ollama: bool
    versao: str | None
    computador: ComputadorLido
    perfis: list[PerfilLido]
    recomendado: PerfilId
    configuracao: ConfiguracaoIA
    # O que vale agora, depois de juntar a escolha e a recomendação.
    perfil: PerfilId
    modelo: str | None
    pronto: bool
    modelos_instalados: list[str]


class Pergunta(_Entrada):
    pergunta: Annotated[Texto, StringConstraints(min_length=2)]
    # Pergunta feita logo antes, para entender "e com vantagem?".
    anterior: Texto = ""
    livro: Literal["phb", "dmg"] | None = None
    # As regras da casa desta campanha entram na resposta.
    campanha_id: Annotated[str, StringConstraints(max_length=36)] | None = None


class PedidoCriacao(_Entrada):
    tipo: Literal["pnj", "faccao", "localizacao", "missao", "evento", "aventura"]
    pedido: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    campanha_id: Annotated[str, StringConstraints(max_length=36)] | None = None


class CampoProposto(BaseModel):
    chave: str
    rotulo: str
    linhas: int
    texto: str


class Proposta(BaseModel):
    """Sugestão da IA. Nada é gravado até a pessoa guardar."""

    tipo: str
    nome: str
    campos: list[CampoProposto]
    modelo: str


class BaixarModelo(_Entrada):
    modelo: NomeModelo


class Fonte(BaseModel):
    numero: int
    tipo: Literal["registro", "secao", "regra"]
    referencia_id: str
    titulo: str
    caminho: str
    # Regra da casa não tem página.
    referencia: Referencia | None
    texto: str


class EventoFontes(BaseModel):
    tipo: Literal["fontes"] = "fontes"
    fontes: list[Fonte]


class EventoTexto(BaseModel):
    tipo: Literal["texto"] = "texto"
    texto: str


class EventoFim(BaseModel):
    tipo: Literal["fim"] = "fim"
    situacao: Literal["respondida", "nao_encontrada", "trechos"]
    texto: str = ""
    citadas: list[int] = []
    avisos: list[str] = []
    modelo: str | None = None


class EventoProgresso(BaseModel):
    tipo: Literal["progresso"] = "progresso"
    baixado: int
    total: int


class EventoErro(BaseModel):
    tipo: Literal["erro"] = "erro"
    detalhe: str


EventoIA = EventoFontes | EventoTexto | EventoFim | EventoProgresso | EventoErro
