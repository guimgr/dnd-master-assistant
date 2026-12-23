from fastapi import APIRouter, status

from app.api.dependencies import CatalogoDep, ItensProprios
from app.schemas.item_magico import EntregarItem, ItemMagicoLista, ItemProprio, ItemProprioGravar
from app.schemas.personagem import PersonagemDetalhe
from app.services.catalogo import list_magic_items

router = APIRouter(prefix="/itens-magicos", tags=["itens mágicos"])


@router.get("", response_model=list[ItemMagicoLista])
def list_itens(catalogo: CatalogoDep):
    return list_magic_items(catalogo)


@router.get("/proprios", response_model=list[ItemProprio])
def list_proprios(itens: ItensProprios, excluidos: bool = False):
    return itens.list(excluidos=excluidos)


@router.post("/proprios", response_model=ItemProprio, status_code=status.HTTP_201_CREATED)
def create_proprio(data: ItemProprioGravar, itens: ItensProprios):
    return itens.create(data)


@router.put("/proprios/{item_id}", response_model=ItemProprio)
def update_proprio(item_id: str, data: ItemProprioGravar, itens: ItensProprios):
    return itens.update(item_id, data)


@router.delete("/proprios/{item_id}", response_model=ItemProprio)
def delete_proprio(item_id: str, itens: ItensProprios):
    return itens.delete(item_id)


@router.post("/proprios/{item_id}/restaurar", response_model=ItemProprio)
def restore_proprio(item_id: str, itens: ItensProprios):
    return itens.restore(item_id)


@router.post("/proprios/{item_id}/entregar", response_model=PersonagemDetalhe)
def give_proprio(item_id: str, data: EntregarItem, itens: ItensProprios):
    return itens.give(item_id, data.personagem_id)
