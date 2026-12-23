from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.rules_engine.lealdade import Lealdade
from app.rules_engine.renome import Renome
from app.schemas.calendario import CalendarioVisivel
from app.schemas.campanha import Nome, TextoCurto, TextoLongo

Tipo = Literal["pnj", "faccao", "localizacao", "missao", "evento", "aventura", "regra"]
Visibilidade = Literal["mestre", "grupo"]
Chave = Annotated[str, StringConstraints(min_length=1, max_length=36)]
Verbo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class Campo(BaseModel):
    """Um campo próprio do tipo. `publico` diz se os jogadores o leem."""

    chave: str
    rotulo: str
    publico: bool = False
    linhas: int = 1
    opcoes: list[str] = []
    # Preenchido pelo aplicativo, fora do formulário.
    oculto: bool = False


def _c(chave: str, rotulo: str, linhas: int = 1, *, publico: bool = False, opcoes=()) -> Campo:
    return Campo(chave=chave, rotulo=rotulo, linhas=linhas, publico=publico, opcoes=list(opcoes))


# Fonte única dos campos: a interface monta os formulários daqui, e a visão dos jogadores
# só usa os que têm `publico`.
CAMPOS: dict[Tipo, list[Campo]] = {
    "pnj": [
        _c("especie", "Espécie", publico=True),
        _c("ocupacao", "Ocupação", publico=True),
        _c("aparencia", "Aparência", 2, publico=True),
        # Livro do Mestre, p. 32
        _c("atitude", "Atitude", opcoes=("Amigável", "Indiferente", "Hostil")),
        _c("alinhamento", "Alinhamento"),
        _c("personalidade", "Personalidade", 2),
        _c("motivacao", "Motivação", 2),
        _c("objetivos", "Objetivos", 2),
        _c("medos", "Medos", 2),
        _c("segredo", "Segredo", 2),
        _c("conhecimentos", "O que sabe", 3),
        _c("estatisticas", "Bloco de estatísticas"),
        _c("historico", "Histórico de interações", 4),
    ],
    "faccao": [
        _c("sede", "Sede", publico=True),
        _c("classificacoes", "Títulos e classificações", 3, publico=True),
        _c("objetivos", "Objetivos", 3),
        _c("recursos", "Recursos", 2),
        _c("segredo", "Segredo", 2),
    ],
    "localizacao": [
        _c("tipo_lugar", "Tipo de lugar", publico=True),
        _c("caracteristicas", "Características", 3, publico=True),
        _c("perigos", "Perigos", 2),
        _c("segredo", "Segredo", 2),
    ],
    "missao": [
        _c(
            "situacao",
            "Situação",
            publico=True,
            opcoes=("Oferecida", "Em andamento", "Concluída", "Fracassada"),
        ),
        _c("objetivo", "Objetivo", 2, publico=True),
        _c("recompensa", "Recompensa", 2, publico=True),
        _c("prazo", "Prazo", publico=True),
        _c("complicacoes", "Complicações", 2),
        _c("consequencias", "Consequências", 2),
    ],
    "evento": [
        _c("data", "Data no mundo", publico=True),
        _c("situacao", "Situação", opcoes=("Previsto", "Aconteceu", "Evitado")),
        _c("consequencias", "Consequências", 3),
    ],
    "aventura": [
        _c("situacao", "Situação", opcoes=("Em preparação", "Em andamento", "Concluída")),
        _c("niveis", "Níveis"),
        _c("premissa", "Premissa", 3),
        _c("conflito", "Conflito principal", 3),
        _c("ganchos", "Ganchos", 3),
        _c("objetivos", "Objetivos dos personagens", 3),
        _c("antagonistas", "Antagonistas", 3),
        _c("locais", "Locais", 3),
        _c("encontros_sociais", "Encontros de interação social", 3),
        _c("encontros_exploracao", "Encontros de exploração", 3),
        _c("encontros_combate", "Encontros de combate", 3),
        _c("consequencias", "Possíveis consequências", 3),
        _c("desfechos", "Desfechos", 3),
        _c("recompensas", "Recompensas", 3),
    ],
    # Livro do Mestre, p. 13: regras novas ou mudadas, propostas como experimento, e as
    # interpretações que a mesa registrou.
    "regra": [
        _c("situacao", "Situação", publico=True, opcoes=("Em teste", "Valendo", "Abandonada")),
        _c(
            "natureza",
            "Natureza",
            publico=True,
            opcoes=(
                "Regra nova",
                "Mudança de uma regra",
                "Interpretação",
                "Regra opcional do livro",
            ),
        ),
        _c("texto", "Como funciona", 5, publico=True),
        _c("referencia", "Onde está no livro", publico=True),
        _c("motivo", "Por que a mesa usa", 2),
        # Chave do registro do livro que ela muda. O registro continua igual.
        Campo(chave="registro", rotulo="Registro do livro", oculto=True),
    ],
}


def publicos(tipo: Tipo) -> set[str]:
    return {campo.chave for campo in CAMPOS[tipo] if campo.publico}


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EntidadeCriar(_Entrada):
    campanha_id: Chave
    tipo: Tipo
    nome: Nome


class EntidadeEditar(_Entrada):
    """Campos ausentes não são alterados. `dados` e `renome` são mesclados chave a chave."""

    nome: Nome = ""
    resumo: TextoLongo = ""
    dados: dict[TextoCurto, TextoLongo] = {}
    # Um valor nulo tira o personagem da lista.
    renome: dict[Chave, Annotated[int, Field(ge=0, le=999)] | None] = {}
    notas_mestre: TextoLongo = ""
    visibilidade: Visibilidade = "mestre"


class EntidadeResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campanha_id: str
    campanha: str
    tipo: Tipo
    nome: str
    resumo: str
    dados: dict[str, str]
    notas_mestre: str
    visibilidade: Visibilidade
    criado_em: datetime
    atualizado_em: datetime
    excluido_em: datetime | None


class Ponta(BaseModel):
    """Um dos lados da relação. `tipo` é "personagem" quando é uma ficha."""

    id: str
    tipo: Tipo | Literal["personagem"]
    nome: str


class RelacaoDetalhe(BaseModel):
    id: str
    origem: Ponta
    tipo: str
    destino: Ponta
    descricao: str
    visibilidade: Visibilidade


class RenomeDe(BaseModel):
    """`chave` é "grupo" ou o personagem."""

    chave: str
    nome: str
    renome: Renome


class EntidadeDetalhe(EntidadeResumo):
    relacoes: list[RelacaoDetalhe]
    renome: list[RenomeDe]
    lealdade: Lealdade | None


class MudarLealdade(_Entrada):
    acao: Literal["comecar", "mudar", "parar"]
    # Quanto somar ou tirar, em "mudar".
    valor: Annotated[int, Field(ge=-20, le=20)] = 0


class RelacaoCriar(_Entrada):
    origem_id: Chave
    destino_id: Chave | None = None
    personagem_id: Chave | None = None
    tipo: Verbo
    descricao: TextoLongo = ""
    visibilidade: Visibilidade = "mestre"

    @model_validator(mode="after")
    def _one_target(self):
        if (self.destino_id is None) == (self.personagem_id is None):
            raise ValueError("Escolha um destino.")
        if self.destino_id == self.origem_id:
            raise ValueError("Uma relação liga duas coisas diferentes.")
        return self


class RelacaoEditar(_Entrada):
    tipo: Verbo = ""
    descricao: TextoLongo = ""
    visibilidade: Visibilidade = "mestre"


# Visão dos jogadores. Modelos próprios: um campo novo do mestre não aparece aqui por engano.


class CampoVisivel(BaseModel):
    rotulo: str
    texto: str


class RelacaoVisivel(BaseModel):
    origem: Ponta
    tipo: str
    destino: Ponta


class RenomeVisivel(BaseModel):
    nome: str
    valor: int


class EntidadeVisivel(BaseModel):
    id: str
    tipo: Tipo
    nome: str
    resumo: str
    campos: list[CampoVisivel]
    renome: list[RenomeVisivel]


class SessaoVisivel(BaseModel):
    numero: int
    titulo: str
    data: str
    resumo: str


class VisaoJogadores(BaseModel):
    nome: str
    cenario: str
    descricao: str
    entidades: list[EntidadeVisivel]
    relacoes: list[RelacaoVisivel]
    sessoes: list[SessaoVisivel]
    calendario: CalendarioVisivel | None
