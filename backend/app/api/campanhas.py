from fastapi import APIRouter, status

from app.api.dependencies import Campanhas
from app.schemas.campanha import CampanhaCriar, CampanhaDetalhe, CampanhaEditar, CampanhaResumo

router = APIRouter(prefix="/campanhas", tags=["campanhas"])


@router.get("", response_model=list[CampanhaResumo])
def list_campanhas(campanhas: Campanhas, excluidas: bool = False):
    return campanhas.list(excluidas=excluidas)


@router.post("", response_model=CampanhaDetalhe, status_code=status.HTTP_201_CREATED)
def create_campanha(data: CampanhaCriar, campanhas: Campanhas):
    return campanhas.create(data)


@router.get("/{campanha_id}", response_model=CampanhaDetalhe)
def get_campanha(campanha_id: str, campanhas: Campanhas):
    return campanhas.get(campanha_id)


@router.patch("/{campanha_id}", response_model=CampanhaDetalhe)
def update_campanha(campanha_id: str, data: CampanhaEditar, campanhas: Campanhas):
    return campanhas.update(campanha_id, data)


@router.delete("/{campanha_id}", response_model=CampanhaDetalhe)
def delete_campanha(campanha_id: str, campanhas: Campanhas):
    return campanhas.delete(campanha_id)


@router.post("/{campanha_id}/restaurar", response_model=CampanhaDetalhe)
def restore_campanha(campanha_id: str, campanhas: Campanhas):
    return campanhas.restore(campanha_id)
