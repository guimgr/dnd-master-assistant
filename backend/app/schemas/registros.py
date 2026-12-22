"""Conteúdo dos registros extraídos dos livros. Um esquema por categoria."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Categoria = Literal[
    "antecedente",
    "armadilha",
    "bencao",
    "classe",
    "condicao",
    "contagio",
    "criatura",
    "equipamento",
    "equipamento_cerco",
    "especie",
    "glossario",
    "instalacao_bastiao",
    "item_magico",
    "magia",
    "opcao_classe",
    "perigo",
    "subclasse",
    "talento",
    "veneno",
]
Raridade = Literal["Comum", "Incomum", "Raro", "Muito raro", "Lendário", "Artefato"]
Atributo = Literal["Força", "Destreza", "Constituição", "Inteligência", "Sabedoria", "Carisma"]
Escola = Literal[
    "Abjuração",
    "Adivinhação",
    "Encantamento",
    "Evocação",
    "Ilusão",
    "Invocação",
    "Necromancia",
    "Transmutação",
]


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Blocos de texto. Negrito e itálico usam a notação do Markdown.


class Texto(Modelo):
    tipo: Literal["paragrafo", "item", "titulo"]
    texto: str


class Tabela(Modelo):
    tipo: Literal["tabela"] = "tabela"
    titulo: str
    colunas: list[str]
    linhas: list[list[str]]


class Quadro(Modelo):
    tipo: Literal["quadro"] = "quadro"
    titulo: str
    blocos: list["Bloco"]


Bloco = Annotated[Texto | Tabela | Quadro, Field(discriminator="tipo")]


# Conteúdo por categoria


class Traco(Modelo):
    nome: str
    texto: str


class Caracteristica(Traco):
    nivel: int = Field(ge=1, le=20)


class Magia(Modelo):
    circulo: int = Field(ge=0, le=9)
    escola: Escola
    classes: list[str] = Field(min_length=1)
    tempo_conjuracao: str
    ritual: bool
    alcance: str
    verbal: bool
    somatico: bool
    material: str | None
    material_custo_pc: int | None
    material_consumido: bool
    duracao: str
    concentracao: bool


class Classe(Modelo):
    dado_vida: int
    atributo_primario: str
    salvaguardas: list[Atributo] = Field(min_length=2, max_length=2)
    pericias: str
    armas: str
    armaduras: str
    ferramentas: str | None
    equipamento_inicial: str
    progressao: Tabela
    caracteristicas: list[Caracteristica]
    subclasses: list[str]


class Subclasse(Modelo):
    classe: str
    lema: str
    caracteristicas: list[Caracteristica]


class Especie(Modelo):
    tipo_criatura: str
    tamanho: str
    deslocamento: str
    tracos: list[Traco]


class Antecedente(Modelo):
    atributos: list[Atributo] = Field(min_length=3, max_length=3)
    talento: str
    pericias: list[str] = Field(min_length=2, max_length=2)
    ferramentas: str
    equipamento: str


class Talento(Modelo):
    categoria: Literal["Origem", "Geral", "Estilo de Luta", "Dádiva Épica"]
    pre_requisito: str | None
    repetivel: bool
    beneficios: list[Traco]


class OpcaoClasse(Modelo):
    classe: str
    tipo: Literal["Invocação Mística", "Metamagia", "Manobra"]
    pre_requisito: str | None
    custo: str | None


class Equipamento(Modelo):
    tipo: str
    custo: str | None
    custo_pc: int | None
    peso: str | None
    dano: str | None = None
    tipo_dano: str | None = None
    propriedades: list[str] = []
    maestria: str | None = None
    classe_armadura: str | None = None
    forca_minima: int | None = None
    desvantagem_furtividade: bool | None = None
    detalhes: dict[str, str] = {}


class Glossario(Modelo):
    marcador: str | None


class ValorAtributo(Modelo):
    valor: int
    modificador: int
    salvaguarda: int


class AcaoCriatura(Traco):
    secao: str


class Criatura(Modelo):
    descricao: str
    classe_armadura: str
    iniciativa: str | None
    pontos_vida: str
    deslocamento: str
    atributos: dict[Atributo, ValorAtributo]
    detalhes: dict[str, str]
    nivel_desafio: str | None
    xp: int | None
    acoes: list[AcaoCriatura]


# Livro do Mestre


class ItemMagico(Modelo):
    categoria: Literal[
        "Anel", "Arma", "Armadura", "Cajado", "Cetro", "Item maravilhoso", "Pergaminho", "Poção",
        "Varinha",
    ]  # fmt: skip
    subtipo: str | None
    # Vazio quando o livro diz "raridade variável".
    raridades: list[Raridade]
    raridade_texto: str
    sintonizacao: bool
    sintonizacao_requisito: str | None


class InstalacaoBastiao(Modelo):
    nivel: int = Field(ge=1, le=20)
    pre_requisito: str | None
    espaco: Literal["Apertado", "Espaçoso", "Vasto"]
    contratados: str
    ordem: str


class Gravidade(Modelo):
    gravidade: Literal["mortal", "incômoda"]
    nivel_minimo: int = Field(ge=1, le=20)
    nivel_maximo: int = Field(ge=1, le=20)


class Armadilha(Modelo):
    gravidades: list[Gravidade] = Field(min_length=1)
    gatilho: str
    duracao: str


class Perigo(Modelo):
    gravidades: list[Gravidade] = Field(min_length=1)


class Veneno(Modelo):
    tipo: Literal["contato", "ferimento", "inalação", "ingestão"]
    custo: str
    custo_pc: int


class EquipamentoCerco(Modelo):
    tamanho: str
    classe_armadura: int
    pontos_vida: int
    acoes: list[Traco]


class Bencao(Modelo):
    tipo: Literal["bênção", "mercê"]


class Contagio(Modelo):
    efeitos: list[Traco]


CONTENT_MODELS: dict[Categoria, type[Modelo]] = {
    "antecedente": Antecedente,
    "armadilha": Armadilha,
    "bencao": Bencao,
    "classe": Classe,
    "condicao": Glossario,
    "contagio": Contagio,
    "criatura": Criatura,
    "equipamento": Equipamento,
    "equipamento_cerco": EquipamentoCerco,
    "especie": Especie,
    "glossario": Glossario,
    "instalacao_bastiao": InstalacaoBastiao,
    "item_magico": ItemMagico,
    "magia": Magia,
    "opcao_classe": OpcaoClasse,
    "perigo": Perigo,
    "subclasse": Subclasse,
    "talento": Talento,
    "veneno": Veneno,
}
