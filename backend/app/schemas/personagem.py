from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.rules_engine.base import PERICIAS
from app.rules_engine.tipos import Calculo
from app.schemas.campanha import Nome, TextoCurto, TextoLongo
from app.schemas.registros import Atributo

FORMATO = "dnd-master-assistant/personagem"

Chave = Annotated[str, StringConstraints(max_length=160)]
Metodo = Literal["padrao", "pontos", "rolagem", "manual"]
Quantia = Annotated[int, Field(ge=0, le=10_000_000)]
Uso = Annotated[int, Field(ge=0, le=999)]

_ATRIBUTOS = Atributo.__args__
ALVOS_DE_AJUSTE = {
    "ataque", "ataque_magia", "ca", "cd_magia", "dano", "deslocamento", "iniciativa",
    "percepcao_passiva", "pericias", "pv", "salvaguardas",
    *(f"atributo:{nome}" for nome in _ATRIBUTOS),
    *(f"salvaguarda:{nome}" for nome in _ATRIBUTOS),
    *(f"pericia:{nome}" for nome in PERICIAS),
}  # fmt: skip


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ItemInventario(Modelo):
    id: Annotated[str, StringConstraints(min_length=1, max_length=40)]
    nome: Nome
    chave: Chave | None = None
    quantidade: Annotated[int, Field(ge=0, le=100_000)] = 1
    equipado: bool = False
    # O equipamento inicial pode ser refeito sem mexer no que a pessoa adicionou.
    origem: Literal["inicial", "manual"] = "manual"
    notas: TextoCurto = ""


class AjusteManual(Modelo):
    alvo: Annotated[str, Field(json_schema_extra={"enum": sorted(ALVOS_DE_AJUSTE)})]
    valor: Annotated[float, Field(ge=-1000, le=1000)]
    motivo: TextoCurto = ""


class Moedas(Modelo):
    pc: Quantia = 0
    pp: Quantia = 0
    pe: Quantia = 0
    po: Quantia = 0
    pl: Quantia = 0


class FichaDados(Modelo):
    versao: Literal[1] = 1
    nivel: Annotated[int, Field(ge=1, le=20)] = 1
    xp: Quantia = 0
    classe: Chave | None = None
    subclasse: Chave | None = None
    especie: Chave | None = None
    antecedente: Chave | None = None
    metodo_atributos: Metodo = "padrao"
    atributos: dict[Atributo, Annotated[int, Field(ge=1, le=30)] | None] = {}
    rolagens: Annotated[list[Annotated[int, Field(ge=3, le=18)]], Field(max_length=6)] = []
    escolhas: dict[Chave, Annotated[list[Chave], Field(max_length=120)]] = {}
    pv_rolados: dict[
        Annotated[str, StringConstraints(pattern=r"^([2-9]|1\d|20)$")],
        Annotated[int, Field(ge=1, le=12)],
    ] = {}
    inventario: Annotated[list[ItemInventario], Field(max_length=500)] = []
    ajustes: Annotated[list[AjusteManual], Field(max_length=100)] = []
    equipamento_recebido: bool = False
    moedas: Moedas = Moedas()
    moedas_iniciais_po: Quantia = 0
    alinhamento: TextoCurto = ""
    aparencia: TextoLongo = ""
    personalidade: TextoLongo = ""
    historia: TextoLongo = ""
    notas: TextoLongo = ""


class EstadoDados(Modelo):
    # Vazio quer dizer PV cheio.
    pv_atual: Quantia | None = None
    pv_temporarios: Uso = 0
    dados_vida_gastos: Annotated[int, Field(ge=0, le=20)] = 0
    espacos_gastos: dict[Annotated[str, StringConstraints(pattern=r"^[1-9]$")], Uso] = {}
    pacto_gastos: Uso = 0
    recursos_gastos: dict[Chave, Uso] = {}
    sucessos_morte: Annotated[int, Field(ge=0, le=3)] = 0
    falhas_morte: Annotated[int, Field(ge=0, le=3)] = 0
    morto: bool = False
    inspiracao: bool = False
    exaustao: Annotated[int, Field(ge=0, le=6)] = 0
    condicoes: Annotated[list[Chave], Field(max_length=20)] = []
    concentracao: Chave | None = None


# Entrada


class PersonagemCriar(Modelo):
    nome: Nome
    jogador: TextoCurto = ""
    campanha_id: Chave | None = None


class PersonagemEditar(Modelo):
    """Campos ausentes não mudam. Em `ficha` e `estado` vale o mesmo, campo a campo.

    `atributos`, `escolhas`, `moedas`, `espacos_gastos` e `recursos_gastos` são mesclados chave a
    chave. Valor vazio ou zero remove a chave.
    """

    nome: Nome = ""
    jogador: TextoCurto = ""
    campanha_id: Chave | None = None
    ficha: FichaDados = FichaDados()
    estado: EstadoDados = EstadoDados()


class MudarPV(Modelo):
    tipo: Literal["dano", "cura", "temporarios"]
    valor: Annotated[int, Field(ge=0, le=9999)]
    critico: bool = False


class Descansar(Modelo):
    tipo: Literal["curto", "longo"]
    # Resultado de cada Dado de Vida gasto no Descanso Curto.
    dados: Annotated[list[int], Field(max_length=20)] = []


class ReceberEquipamento(Modelo):
    refazer: bool = False


class PersonagemExportado(Modelo):
    formato: Literal["dnd-master-assistant/personagem"] = FORMATO
    versao: Literal[1] = 1
    nome: Nome
    jogador: TextoCurto = ""
    ficha: FichaDados
    estado: EstadoDados


# Saída


class PersonagemResumo(BaseModel):
    id: str
    nome: str
    jogador: str
    campanha_id: str | None
    campanha: str | None
    nivel: int
    classe: str | None
    subclasse: str | None
    especie: str | None
    pv_atual: int
    pv_maximo: int
    classe_armadura: int
    pendencias: int
    atualizado_em: datetime
    excluido_em: datetime | None


class PersonagemDetalhe(BaseModel):
    id: str
    nome: str
    jogador: str
    campanha_id: str | None
    ficha: FichaDados
    # Já dentro dos limites da ficha atual, com pv_atual sempre preenchido.
    estado: EstadoDados
    calculo: Calculo
    criado_em: datetime
    atualizado_em: datetime
    excluido_em: datetime | None


class OpcaoCriacao(BaseModel):
    chave: str
    nome: str
    pagina: int
    # Linhas curtas para comparar as opções: rótulo e valor.
    resumo: dict[str, str]
    # Só nas subclasses: a chave da classe.
    classe: str | None = None
    rejeitado: bool


class OpcoesCriacao(BaseModel):
    classes: list[OpcaoCriacao]
    subclasses: list[OpcaoCriacao]
    especies: list[OpcaoCriacao]
    antecedentes: list[OpcaoCriacao]


class MagiaLista(BaseModel):
    chave: str
    nome: str
    pagina: int
    circulo: int
    escola: str
    classes: list[str]
    tempo_conjuracao: str
    ritual: bool
    alcance: str
    componentes: str
    duracao: str
    concentracao: bool
    rejeitado: bool


class EquipamentoLista(BaseModel):
    chave: str
    nome: str
    pagina: int
    tipo: str
    custo: str | None
    custo_pc: int | None
    peso: str | None
    dano: str | None
    tipo_dano: str | None
    propriedades: list[str]
    maestria: str | None
    classe_armadura: str | None
    forca_minima: int | None
    desvantagem_furtividade: bool
    rejeitado: bool
