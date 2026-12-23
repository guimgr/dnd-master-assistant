from fastapi import APIRouter, status

from app.api.dependencies import Combates
from app.rules_engine.encontro import Dificuldade, avaliar
from app.schemas.combate import (
    CombateCriar,
    CombateDetalhe,
    CombateEditar,
    CombateResumo,
    EncontroConta,
    EventoNovo,
)

router = APIRouter(prefix="/combates", tags=["combates"])


@router.get("", response_model=list[CombateResumo])
def list_combates(combates: Combates, excluidos: bool = False):
    return combates.list(excluidos=excluidos)


@router.post("", response_model=CombateDetalhe, status_code=status.HTTP_201_CREATED)
def create_combate(data: CombateCriar, combates: Combates):
    return combates.create(data)


@router.post("/provisao", response_model=Dificuldade)
def encounter_budget(data: EncontroConta):
    """Provisão de XP para um grupo, sem precisar de um combate."""
    return avaliar(data.niveis, [])


@router.get("/{combate_id}", response_model=CombateDetalhe)
def get_combate(combate_id: str, combates: Combates):
    return combates.get(combate_id)


@router.patch("/{combate_id}", response_model=CombateDetalhe)
def update_combate(combate_id: str, data: CombateEditar, combates: Combates):
    return combates.update(combate_id, data)


@router.delete("/{combate_id}", response_model=CombateDetalhe)
def delete_combate(combate_id: str, combates: Combates):
    return combates.delete(combate_id)


@router.post("/{combate_id}/restaurar", response_model=CombateDetalhe)
def restore_combate(combate_id: str, combates: Combates):
    return combates.restore(combate_id)


@router.post("/{combate_id}/eventos", response_model=CombateDetalhe)
def add_event(combate_id: str, data: EventoNovo, combates: Combates):
    return combates.act(combate_id, data)


@router.post("/{combate_id}/desfazer", response_model=CombateDetalhe)
def undo_event(combate_id: str, combates: Combates):
    return combates.undo(combate_id)


@router.post("/{combate_id}/refazer", response_model=CombateDetalhe)
def redo_event(combate_id: str, combates: Combates):
    return combates.redo(combate_id)
