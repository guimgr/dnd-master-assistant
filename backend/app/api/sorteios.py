from fastapi import APIRouter

from app.api.dependencies import Sorteios
from app.schemas.sorteio import (
    Gerado,
    Gerar,
    GerarPnj,
    GerarTesouro,
    Improviso,
    PnjGerado,
    Sortear,
    Sorteio,
    TabelaDetalhe,
    TabelaResumo,
    Tesouro,
)
from app.services.geradores import GeradorService
from app.services.sorteios import quick_numbers

# Nada daqui é gravado: a pessoa decide o que guardar.
router = APIRouter(prefix="/sorteios", tags=["sorteios"])


@router.get("/tabelas", response_model=list[TabelaResumo])
def list_tabelas(sorteios: Sorteios):
    return sorteios.summaries()


@router.get("/tabelas/{tabela_id}", response_model=TabelaDetalhe)
def get_tabela(tabela_id: str, sorteios: Sorteios):
    return sorteios.open(tabela_id)


@router.post("", response_model=Sorteio)
def draw(data: Sortear, sorteios: Sorteios):
    return sorteios.draw(data)


@router.post("/pnj", response_model=PnjGerado)
def generate_npc(data: GerarPnj, sorteios: Sorteios):
    return sorteios.npc(data)


@router.post("/gerar", response_model=Gerado)
def generate(data: Gerar, sorteios: Sorteios):
    return GeradorService(sorteios).generate(data)


@router.post("/tesouro", response_model=Tesouro)
def generate_treasure(data: GerarTesouro, sorteios: Sorteios):
    return sorteios.treasure(data)


@router.get("/improviso", response_model=Improviso)
def get_improviso():
    """CDs típicas e dano improvisado. Livro do Mestre, p. 29 a 31."""
    return quick_numbers()
