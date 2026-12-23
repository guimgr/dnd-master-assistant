from fastapi import APIRouter, status

from app.api.dependencies import Viagens
from app.schemas.estrada import (
    CriarNaCampanha,
    EstagioEditar,
    ResumoDeEstrada,
    TesteDeViagem,
    ViagemDetalhe,
    ViagemEditar,
    ViajanteNovo,
)

router = APIRouter(prefix="/viagens", tags=["viagens"])
STAGE = "/{viagem_id}/estagios/{estagio_id}"


@router.get("", response_model=list[ResumoDeEstrada])
def list_viagens(viagens: Viagens, excluidos: bool = False):
    return viagens.list(excluidos=excluidos)


@router.post("", response_model=ViagemDetalhe, status_code=status.HTTP_201_CREATED)
def create_viagem(data: CriarNaCampanha, viagens: Viagens):
    return viagens.create(data)


@router.get("/{viagem_id}", response_model=ViagemDetalhe)
def get_viagem(viagem_id: str, viagens: Viagens):
    return viagens.open(viagem_id)


@router.patch("/{viagem_id}", response_model=ViagemDetalhe)
def update_viagem(viagem_id: str, data: ViagemEditar, viagens: Viagens):
    return viagens.update(viagem_id, data)


@router.delete("/{viagem_id}", response_model=ViagemDetalhe)
def delete_viagem(viagem_id: str, viagens: Viagens):
    return viagens.delete(viagem_id)


@router.post("/{viagem_id}/restaurar", response_model=ViagemDetalhe)
def restore_viagem(viagem_id: str, viagens: Viagens):
    return viagens.restore(viagem_id)


@router.post("/{viagem_id}/viajantes", response_model=ViagemDetalhe)
def add_viajante(viagem_id: str, data: ViajanteNovo, viagens: Viagens):
    return viagens.add_traveler(viagem_id, data)


@router.delete("/{viagem_id}/viajantes/{viajante_id}", response_model=ViagemDetalhe)
def remove_viajante(viagem_id: str, viajante_id: str, viagens: Viagens):
    return viagens.remove_traveler(viagem_id, viajante_id)


@router.post("/{viagem_id}/estagios", response_model=ViagemDetalhe)
def add_estagio(viagem_id: str, viagens: Viagens):
    return viagens.add_stage(viagem_id)


@router.patch(STAGE, response_model=ViagemDetalhe)
def update_estagio(viagem_id: str, estagio_id: str, data: EstagioEditar, viagens: Viagens):
    return viagens.update_stage(viagem_id, estagio_id, data)


@router.delete(STAGE, response_model=ViagemDetalhe)
def remove_estagio(viagem_id: str, estagio_id: str, viagens: Viagens):
    return viagens.remove_stage(viagem_id, estagio_id)


@router.post(f"{STAGE}/clima", response_model=ViagemDetalhe)
def roll_clima(viagem_id: str, estagio_id: str, viagens: Viagens):
    return viagens.weather(viagem_id, estagio_id)


@router.post(f"{STAGE}/distancia", response_model=ViagemDetalhe)
def roll_distancia(viagem_id: str, estagio_id: str, viagens: Viagens):
    return viagens.distance(viagem_id, estagio_id)


@router.post(f"{STAGE}/testes", response_model=ViagemDetalhe)
def roll_teste(viagem_id: str, estagio_id: str, data: TesteDeViagem, viagens: Viagens):
    return viagens.test(viagem_id, estagio_id, data)


@router.post(f"{STAGE}/concluir", response_model=ViagemDetalhe)
def finish_estagio(viagem_id: str, estagio_id: str, viagens: Viagens):
    return viagens.finish(viagem_id, estagio_id)
