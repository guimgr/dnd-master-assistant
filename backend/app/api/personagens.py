from fastapi import APIRouter, status

from app.api.dependencies import Personagens
from app.schemas.personagem import (
    Comprar,
    Descansar,
    MudarPV,
    OpcoesCriacao,
    PersonagemCriar,
    PersonagemDetalhe,
    PersonagemEditar,
    PersonagemExportado,
    PersonagemResumo,
    ReceberEquipamento,
    Vender,
)

router = APIRouter(prefix="/personagens", tags=["personagens"])


@router.get("", response_model=list[PersonagemResumo])
def list_personagens(personagens: Personagens, excluidos: bool = False):
    return personagens.list(excluidos=excluidos)


@router.post("", response_model=PersonagemDetalhe, status_code=status.HTTP_201_CREATED)
def create_personagem(data: PersonagemCriar, personagens: Personagens):
    return personagens.create(data)


@router.get("/opcoes", response_model=OpcoesCriacao)
def list_creation_options(personagens: Personagens):
    return personagens.options()


@router.post("/importar", response_model=PersonagemDetalhe, status_code=status.HTTP_201_CREATED)
def import_personagem(data: PersonagemExportado, personagens: Personagens):
    return personagens.import_file(data)


@router.get("/{personagem_id}", response_model=PersonagemDetalhe)
def get_personagem(personagem_id: str, personagens: Personagens):
    return personagens.get(personagem_id)


@router.patch("/{personagem_id}", response_model=PersonagemDetalhe)
def update_personagem(personagem_id: str, data: PersonagemEditar, personagens: Personagens):
    return personagens.update(personagem_id, data)


@router.delete("/{personagem_id}", response_model=PersonagemDetalhe)
def delete_personagem(personagem_id: str, personagens: Personagens):
    return personagens.delete(personagem_id)


@router.post("/{personagem_id}/restaurar", response_model=PersonagemDetalhe)
def restore_personagem(personagem_id: str, personagens: Personagens):
    return personagens.restore(personagem_id)


@router.post("/{personagem_id}/pv", response_model=PersonagemDetalhe)
def change_hit_points(personagem_id: str, data: MudarPV, personagens: Personagens):
    return personagens.change_hit_points(personagem_id, data)


@router.post("/{personagem_id}/descanso", response_model=PersonagemDetalhe)
def rest(personagem_id: str, data: Descansar, personagens: Personagens):
    return personagens.rest(personagem_id, data)


@router.post("/{personagem_id}/equipamento-inicial", response_model=PersonagemDetalhe)
def receive_equipment(personagem_id: str, data: ReceberEquipamento, personagens: Personagens):
    return personagens.receive_equipment(personagem_id, refazer=data.refazer)


@router.post("/{personagem_id}/compra", response_model=PersonagemDetalhe)
def buy(personagem_id: str, data: Comprar, personagens: Personagens):
    return personagens.buy(personagem_id, data)


@router.post("/{personagem_id}/venda", response_model=PersonagemDetalhe)
def sell(personagem_id: str, data: Vender, personagens: Personagens):
    return personagens.sell(personagem_id, data)


@router.get("/{personagem_id}/exportar", response_model=PersonagemExportado)
def export_personagem(personagem_id: str, personagens: Personagens):
    return personagens.export(personagem_id)
