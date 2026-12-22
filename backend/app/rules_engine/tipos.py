"""Entrada e saída do motor."""

from dataclasses import dataclass, field

from app.rules_engine.base import Ref, Resultado

# Entrada: o que a pessoa escolheu.


@dataclass(frozen=True)
class Item:
    id: str
    nome: str
    chave: str | None = None
    quantidade: int = 1
    equipado: bool = False


@dataclass(frozen=True)
class Ajuste:
    """Mudança escrita pela pessoa: item mágico, regra da mesa ou algo que o motor não calcula."""

    alvo: str
    valor: float
    motivo: str = ""


@dataclass(frozen=True)
class Ficha:
    nivel: int = 1
    classe: str | None = None
    subclasse: str | None = None
    especie: str | None = None
    antecedente: str | None = None
    metodo_atributos: str = "padrao"
    atributos: dict[str, int | None] = field(default_factory=dict)
    rolagens: list[int] = field(default_factory=list)
    escolhas: dict[str, list[str]] = field(default_factory=dict)
    pv_rolados: dict[str, int] = field(default_factory=dict)
    inventario: list[Item] = field(default_factory=list)
    ajustes: list[Ajuste] = field(default_factory=list)
    equipamento_recebido: bool = False


@dataclass(frozen=True)
class Estado:
    """O que muda durante o jogo. pv_atual vazio quer dizer PV cheio."""

    pv_atual: int | None = None
    pv_temporarios: int = 0
    dados_vida_gastos: int = 0
    espacos_gastos: dict[str, int] = field(default_factory=dict)
    pacto_gastos: int = 0
    recursos_gastos: dict[str, int] = field(default_factory=dict)
    sucessos_morte: int = 0
    falhas_morte: int = 0
    morto: bool = False
    inspiracao: bool = False
    exaustao: int = 0
    condicoes: list[str] = field(default_factory=list)
    concentracao: str | None = None


# Saída


@dataclass(frozen=True)
class Opcao:
    valor: str
    nome: str
    disponivel: bool = True
    motivo: str | None = None
    detalhe: str = ""
    # Pode ser escolhida mais de uma vez.
    repetivel: bool = False


@dataclass(frozen=True)
class FiltroMagias:
    """Regra que uma magia precisa cumprir. Lista vazia quer dizer sem restrição."""

    circulo_minimo: int
    circulo_maximo: int
    classes: list[str] = field(default_factory=list)
    escolas: list[str] = field(default_factory=list)
    chaves: list[str] | None = None
    # O que a pessoa já tem por outro caminho.
    excluidas: list[str] = field(default_factory=list)
    ritual: bool = False
    acao: bool = False


@dataclass(frozen=True)
class Escolha:
    id: str
    etapa: str
    titulo: str
    quantidade: int
    selecionadas: list[str]
    # Uma das duas: lista fechada de opções ou regra para magias.
    opcoes: list[Opcao] | None
    magias: FiltroMagias | None
    ajuda: str
    ref: Ref | None
    opcional: bool
    problemas: list[str]


@dataclass(frozen=True)
class Pendencia:
    etapa: str
    texto: str


@dataclass(frozen=True)
class Caracteristica:
    nome: str
    nivel: int | None
    origem: str
    chave: str
    texto: str
    ref: Ref
    # calculado: está nos números. parcial: parte está. texto: só para leitura.
    situacao: str


@dataclass(frozen=True)
class AtributoFicha:
    nome: str
    valor: Resultado
    modificador: int
    salvaguarda: Resultado
    proficiente: bool


@dataclass(frozen=True)
class PericiaFicha:
    nome: str
    atributo: str
    total: Resultado
    grau: str


@dataclass(frozen=True)
class Ataque:
    id: str
    nome: str
    chave: str | None
    bonus: Resultado
    dano: str
    bonus_dano: Resultado
    tipo_dano: str
    alcance: str
    propriedades: list[str]
    maestria: str | None
    notas: list[str]


@dataclass(frozen=True)
class Conjuracao:
    origem: str
    atributo: str
    cd: Resultado
    ataque: Resultado


@dataclass(frozen=True)
class EspacoMagia:
    circulo: int
    total: int


@dataclass(frozen=True)
class MagiaFicha:
    nome: str
    chave: str | None
    circulo: int | None
    origem: str
    atributo: str | None
    # sempre, escolhida ou grimorio (está no livro, mas não preparada)
    preparo: str


@dataclass(frozen=True)
class Recurso:
    # O nome não se repete na ficha e identifica os usos gastos.
    nome: str
    maximo: int
    # curto, longo ou curto_um (um uso no Descanso Curto, todos no Longo)
    recarga: str
    detalhe: str
    origem: str
    ref: Ref


@dataclass(frozen=True)
class Treinamento:
    nome: str
    origem: str


@dataclass(frozen=True)
class Calculo:
    nivel: int
    xp_minimo: int
    xp_proximo: int | None
    classe: str | None
    subclasse: str | None
    especie: str | None
    antecedente: str | None
    tamanho: str | None
    bonus_proficiencia: Resultado
    atributos: list[AtributoFicha]
    pericias: list[PericiaFicha]
    percepcao_passiva: Resultado
    pontos_vida: Resultado
    dado_vida: int | None
    classe_armadura: Resultado
    iniciativa: Resultado
    deslocamento: Resultado
    outros_deslocamentos: list[str]
    sentidos: list[str]
    resistencias: list[str]
    ataques: list[Ataque]
    ataques_por_acao: int
    conjuracoes: list[Conjuracao]
    espacos: list[EspacoMagia]
    pacto: EspacoMagia | None
    magias: list[MagiaFicha]
    recursos: list[Recurso]
    armas: list[Treinamento]
    armaduras: list[Treinamento]
    ferramentas: list[Treinamento]
    idiomas: list[Treinamento]
    caracteristicas: list[Caracteristica]
    peso: float
    capacidade_carga: float
    alertas: list[str]
    sugestao_atributos: dict[str, int] | None
    escolhas: list[Escolha]
    pendencias: list[Pendencia]
    # Descanso Longo concede Inspiração Heroica (traço Eficiente).
    inspiracao_no_descanso: bool
