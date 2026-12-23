from fastapi import APIRouter, status

from app.api.dependencies import CatalogoDep, Criaturas
from app.schemas.combate import CriaturaDados, CriaturaDetalhe, MonstroLista
from app.services.bestiario import list_monsters

router = APIRouter(prefix="/criaturas", tags=["criaturas"])


@router.get("", response_model=list[CriaturaDetalhe])
def list_criaturas(criaturas: Criaturas, excluidas: bool = False):
    return criaturas.list(excluidas=excluidas)


@router.get("/bestiario", response_model=list[MonstroLista])
def list_bestiario(catalogo: CatalogoDep):
    return list_monsters(catalogo)


@router.post("", response_model=CriaturaDetalhe, status_code=status.HTTP_201_CREATED)
def create_criatura(data: CriaturaDados, criaturas: Criaturas):
    return criaturas.create(data)


@router.put("/{criatura_id}", response_model=CriaturaDetalhe)
def update_criatura(criatura_id: str, data: CriaturaDados, criaturas: Criaturas):
    return criaturas.update(criatura_id, data)


@router.delete("/{criatura_id}", response_model=CriaturaDetalhe)
def delete_criatura(criatura_id: str, criaturas: Criaturas):
    return criaturas.delete(criatura_id)


@router.post("/{criatura_id}/restaurar", response_model=CriaturaDetalhe)
def restore_criatura(criatura_id: str, criaturas: Criaturas):
    return criaturas.restore(criatura_id)
