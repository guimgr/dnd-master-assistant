"""Viagens e perseguições."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.rules_engine.base import Ref
from app.rules_engine.perseguicao import Complicacao
from app.rules_engine.perseguicao import Perseguicao as EstadoPerseguicao
from app.rules_engine.viagem import Andamento, Clima, Viajante
from app.rules_engine.viagem import Viagem as EstadoViagem
from app.schemas.campanha import Nome, TextoCurto, TextoLongo
from app.schemas.personagem import Chave

Terreno = Literal[
    "Aquático", "Ártico", "Colina", "Deserto", "Floresta", "Litoral", "Montanha", "Pântano",
    "Pradaria", "Subterrâneo", "Urbano",
]  # fmt: skip
Tamanho = Literal["Minúsculo", "Pequeno", "Médio", "Grande", "Enorme", "Colossal"]
Bonus = Annotated[int, Field(ge=-20, le=40)]
Resultado = Annotated[int, Field(ge=-20, le=100)]
Vantagem = Annotated[int, Field(ge=-1, le=1)]
Estoque = Annotated[float, Field(ge=0, le=1_000_000, allow_inf_nan=False)]
Metros = Annotated[float, Field(ge=0, le=10_000, allow_inf_nan=False)]


class _Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CriarNaCampanha(_Pedido):
    nome: Nome
    campanha_id: Chave | None = None


class ResumoDeEstrada(BaseModel):
    id: str
    nome: str
    campanha_id: str | None
    campanha: str | None
    situacao: str
    atualizado_em: datetime
    excluido_em: datetime | None


# Viagem


class ViajanteNovo(_Pedido):
    """Com personagem, os números vêm da ficha e os daqui são ignorados."""

    personagem_id: Chave | None = None
    nome: TextoCurto = ""
    quantidade: Annotated[int, Field(ge=1, le=1_000)] = 1
    tamanho: Tamanho = "Médio"
    sobrevivencia: Bonus = 0
    percepcao: Bonus = 0
    sabedoria: Bonus = 0


class ViagemEditar(_Pedido):
    """Campos ausentes não são alterados."""

    nome: Nome | None = None
    campanha_id: Chave | None = None
    contar_suprimentos: bool | None = None
    comida_kg: Estoque | None = None
    agua_l: Estoque | None = None
    notas: TextoLongo | None = None


class EstagioEditar(_Pedido):
    inicio: TextoCurto | None = None
    fim: TextoCurto | None = None
    distancia_km: Annotated[float, Field(ge=0, le=100_000, allow_inf_nan=False)] | None = None
    terreno: Terreno | None = None
    movimento: Literal["ritmo", "especial", "veiculo"] | None = None
    ritmo: Literal["Lento", "Normal", "Rápido"] | None = None
    estrada_boa: bool | None = None
    viajante_lento: bool | None = None
    equipamento_artico: bool | None = None
    deslocamento: Annotated[float, Field(gt=0, le=1_000, allow_inf_nan=False)] | None = None
    ignora_terreno: bool | None = None
    km_h: Annotated[float, Field(gt=0, le=1_000, allow_inf_nan=False)] | None = None
    horas_por_dia: Annotated[int, Field(ge=1, le=24)] | None = None
    altitude_elevada: bool | None = None
    clima: Clima | None = None
    atraso_pct: Annotated[int, Field(ge=0, le=1_000)] | None = None
    atraso_horas: Annotated[float, Field(ge=0, le=10_000, allow_inf_nan=False)] | None = None
    notas: TextoLongo | None = None
    concluido: bool | None = None


class TesteDeViagem(_Pedido):
    desafio: Literal["orientar", "forragear", "procurar", "rastrear"]
    viajante_id: Chave
    vantagem: Vantagem = 0
    # Resultado final de quem jogou na mesa.
    total: Resultado | None = None


class TerrenoDeViagem(BaseModel):
    nome: str
    ritmo: str | None
    encontro: str
    forragear: int
    orientar: int
    procurar: int


class ViagemDetalhe(ResumoDeEstrada):
    estado: EstadoViagem
    # Com os números da ficha de cada personagem.
    viajantes: list[Viajante]
    # Na ordem dos estágios.
    andamentos: list[Andamento]
    comida_por_dia: float
    agua_por_dia: float
    terrenos: list[TerrenoDeViagem]
    ref_terreno: Ref


# Perseguição


class CorredorNovo(_Pedido):
    """Com personagem, os números vêm da ficha e os daqui são ignorados, menos a posição."""

    personagem_id: Chave | None = None
    nome: TextoCurto = ""
    lado: Literal["presa", "perseguidor"]
    posicao: Metros = 0
    # Vazia, o aplicativo joga.
    iniciativa: Resultado | None = None
    bonus_iniciativa: Bonus = 0
    deslocamento: Annotated[float, Field(gt=0, le=1_000, allow_inf_nan=False)] = 9
    furtividade: Bonus = 0
    percepcao_passiva: Annotated[int, Field(ge=0, le=60)] = 10
    # Bônus de salvaguarda por atributo. O da Constituição também dá o limite de Correr.
    salvaguardas: dict[
        Literal["Força", "Destreza", "Constituição", "Inteligência", "Sabedoria", "Carisma"], Bonus
    ] = {}
    constituicao: Annotated[int, Field(ge=-5, le=10)] = 0


class PerseguicaoEditar(_Pedido):
    nome: Nome | None = None
    campanha_id: Chave | None = None
    ambiente: Literal["urbana", "natureza"] | None = None


class CorredorEditar(_Pedido):
    posicao: Metros | None = None
    situacao: Literal["ativo", "alcancada", "desistiu", "escapou", "fora"] | None = None


class TurnoDePerseguicao(_Pedido):
    corridas: Annotated[int, Field(ge=0, le=5)] = 1
    resposta: TextoCurto | None = None
    total: Resultado | None = None
    metros: Metros | None = None


class FugaPedida(_Pedido):
    corredor_id: Chave
    a_vista: bool = False
    vantagem: Vantagem = 0
    total: Resultado | None = None


class TentarFuga(_Pedido):
    fugas: Annotated[list[FugaPedida], Field(max_length=100)] = []


class CorredorAgora(BaseModel):
    """O que se calcula para um participante."""

    id: str
    metros: float
    corridas_livres: int
    # O adversário ativo mais próximo.
    alvo: str | None
    distancia: float | None
    complicacao: Complicacao | None


class PerseguicaoDetalhe(ResumoDeEstrada):
    estado: EstadoPerseguicao
    # Na ordem de Iniciativa.
    ordem: list[CorredorAgora]
    da_vez: str | None
    lider: str | None
    percepcao_do_grupo: int | None
    pode_desfazer: bool
