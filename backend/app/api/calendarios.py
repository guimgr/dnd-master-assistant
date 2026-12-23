from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import Calendarios
from app.schemas.calendario import (
    Avancar,
    CalendarioCriar,
    CalendarioDetalhe,
    CalendarioEditar,
    Estrutura,
    MarcoPedido,
)

router = APIRouter(prefix="/campanhas/{campanha_id}/calendario", tags=["calendario"])


@router.get("", response_model=CalendarioDetalhe | None)
def get_calendario(
    campanha_id: str,
    calendarios: Calendarios,
    ano: Annotated[int | None, Query(ge=0, le=99_999)] = None,
    periodo: Annotated[int | None, Query(ge=0, le=59)] = None,
):
    """Vazio enquanto a campanha não tem um. Sem ano e período, abre no mês de hoje."""
    return calendarios.open(campanha_id, ano, periodo)


@router.post("", response_model=CalendarioDetalhe, status_code=status.HTTP_201_CREATED)
def create_calendario(campanha_id: str, data: CalendarioCriar, calendarios: Calendarios):
    return calendarios.create(campanha_id, data)


@router.patch("", response_model=CalendarioDetalhe)
def update_calendario(campanha_id: str, data: CalendarioEditar, calendarios: Calendarios):
    return calendarios.update(campanha_id, data)


@router.put("/estrutura", response_model=CalendarioDetalhe)
def restructure_calendario(campanha_id: str, data: Estrutura, calendarios: Calendarios):
    return calendarios.restructure(campanha_id, data)


@router.post("/avancar", response_model=CalendarioDetalhe)
def advance_calendario(campanha_id: str, data: Avancar, calendarios: Calendarios):
    return calendarios.advance(campanha_id, data)


@router.post("/marcos", response_model=CalendarioDetalhe, status_code=status.HTTP_201_CREATED)
def add_marco(campanha_id: str, data: MarcoPedido, calendarios: Calendarios):
    return calendarios.add_mark(campanha_id, data)


@router.put("/marcos/{marco_id}", response_model=CalendarioDetalhe)
def update_marco(campanha_id: str, marco_id: str, data: MarcoPedido, calendarios: Calendarios):
    return calendarios.update_mark(campanha_id, marco_id, data)


@router.delete("/marcos/{marco_id}", response_model=CalendarioDetalhe)
def remove_marco(campanha_id: str, marco_id: str, calendarios: Calendarios):
    return calendarios.remove_mark(campanha_id, marco_id)
