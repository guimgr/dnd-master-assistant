from fastapi import APIRouter, status

from app.api.dependencies import Armadilhas
from app.schemas.armadilha import ArmadilhaGravar, ArmadilhaPropria, PerigosLista

router = APIRouter(prefix="/armadilhas", tags=["armadilhas e perigos"])


@router.get("", response_model=PerigosLista)
def list_perigos(armadilhas: Armadilhas):
    return armadilhas.from_books()


@router.get("/proprias", response_model=list[ArmadilhaPropria])
def list_proprias(armadilhas: Armadilhas, excluidos: bool = False):
    return armadilhas.list(excluidos=excluidos)


@router.post("/proprias", response_model=ArmadilhaPropria, status_code=status.HTTP_201_CREATED)
def create_propria(data: ArmadilhaGravar, armadilhas: Armadilhas):
    return armadilhas.create(data)


@router.put("/proprias/{item_id}", response_model=ArmadilhaPropria)
def update_propria(item_id: str, data: ArmadilhaGravar, armadilhas: Armadilhas):
    return armadilhas.update(item_id, data)


@router.delete("/proprias/{item_id}", response_model=ArmadilhaPropria)
def delete_propria(item_id: str, armadilhas: Armadilhas):
    return armadilhas.delete(item_id)


@router.post("/proprias/{item_id}/restaurar", response_model=ArmadilhaPropria)
def restore_propria(item_id: str, armadilhas: Armadilhas):
    return armadilhas.restore(item_id)
