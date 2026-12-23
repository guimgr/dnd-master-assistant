from collections.abc import Iterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.dependencies import AssistenteDep
from app.schemas.assistente import (
    BaixarModelo,
    ConfiguracaoIA,
    EstadoIA,
    EventoIA,
    PedidoCriacao,
    Pergunta,
    Proposta,
)

router = APIRouter(prefix="/assistente", tags=["assistente"])

# Um evento por linha, para a resposta aparecer enquanto é escrita.
EVENTS = {200: {"model": EventoIA, "description": "Um evento em JSON por linha."}}


@router.get("", response_model=EstadoIA)
def get_estado(assistente: AssistenteDep):
    return assistente.state()


@router.put("/configuracao", response_model=EstadoIA)
def save_configuracao(data: ConfiguracaoIA, assistente: AssistenteDep):
    return assistente.configure(data)


@router.post("/liberar", response_model=EstadoIA)
def unload(assistente: AssistenteDep):
    """Tira o modelo da memória do computador."""
    return assistente.unload()


@router.post("/baixar", responses=EVENTS)
def download(data: BaixarModelo, assistente: AssistenteDep):
    return _lines(assistente.download(data.modelo))


@router.post("/perguntar", responses=EVENTS)
def ask(data: Pergunta, assistente: AssistenteDep):
    return _lines(assistente.ask(data))


@router.post("/criar", response_model=Proposta)
def create(data: PedidoCriacao, assistente: AssistenteDep):
    """Sugere uma página da campanha. Quem guarda é a pessoa."""
    return assistente.create(data)


def _lines(events: Iterator[EventoIA]) -> StreamingResponse:
    return StreamingResponse(
        (event.model_dump_json() + "\n" for event in events),
        media_type="application/x-ndjson",
    )
