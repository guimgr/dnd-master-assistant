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
    # Item mágico: arma, armadura ou munição comum em que foi feito, e a versão, como "+1".
    base: str | None = None
    variante: str = ""
    sintonizado: bool = False


@dataclass(frozen=True)
class Ajuste:
    """Mudança escrita pela pessoa: item mágico, regra da mesa ou algo que o motor não calcula."""

    alvo: str
    valor: float
    motivo: str = ""


@dataclass(frozen=True)
class OutraClasse:
    """Classe de multiclasse. `niveis` são os níveis do personagem ganhos nela, do 2 em diante."""

    classe: str
    subclasse: str | None = None
    niveis: list[int] = field(default_factory=list)


@dataclass(frozen=True)
class Ficha:
    nivel: int = 1
    # A classe do nível 1. Fica com todos os níveis que não estão em `outras_classes`.
    classe: str | None = None
    subclasse: str | None = None
    outras_classes: list[OutraClasse] = field(default_factory=list)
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
    # Lados do dado, como "10", e quantos já foram gastos.
    dados_vida_gastos: dict[str, int] = field(default_factory=dict)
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
    # Classe que deu a magia. Vazio para espécie e talentos.
    classe: str | None = None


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
class ClasseFicha:
    chave: str
    nome: str
    nivel: int
    subclasse: str | None
    dado_vida: int


@dataclass(frozen=True)
class NovaClasse:
    """Classe em que dá para entrar no próximo nível. `motivo` diz o que falta."""

    chave: str
    nome: str
    dado_vida: int
    motivo: str | None


@dataclass(frozen=True)
class DadosVida:
    lados: int
    total: int


@dataclass(frozen=True)
class Calculo:
    nivel: int
    xp_minimo: int
    xp_proximo: int | None
    # A primeira é a classe inicial.
    classes: list[ClasseFicha]
    especie: str | None
    antecedente: str | None
    tamanho: str | None
    bonus_proficiencia: Resultado
    atributos: list[AtributoFicha]
    pericias: list[PericiaFicha]
    percepcao_passiva: Resultado
    pontos_vida: Resultado
    dados_vida: list[DadosVida]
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
    # Classes em que a pessoa pode ou não entrar ao subir de nível, com o motivo.
    novas_classes: list[NovaClasse]
    escolhas: list[Escolha]
    pendencias: list[Pendencia]
    # Descanso Longo concede Inspiração Heroica (traço Eficiente).
    inspiracao_no_descanso: bool
