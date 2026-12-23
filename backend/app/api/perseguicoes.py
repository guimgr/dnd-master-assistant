from fastapi import APIRouter, status

from app.api.dependencies import Perseguicoes
from app.schemas.estrada import (
    CorredorEditar,
    CorredorNovo,
    CriarNaCampanha,
    PerseguicaoDetalhe,
    PerseguicaoEditar,
    ResumoDeEstrada,
    TentarFuga,
    TurnoDePerseguicao,
)

router = APIRouter(prefix="/perseguicoes", tags=["perseguições"])


@router.get("", response_model=list[ResumoDeEstrada])
def list_perseguicoes(perseguicoes: Perseguicoes, excluidos: bool = False):
    return perseguicoes.list(excluidos=excluidos)


@router.post("", response_model=PerseguicaoDetalhe, status_code=status.HTTP_201_CREATED)
def create_perseguicao(data: CriarNaCampanha, perseguicoes: Perseguicoes):
    return perseguicoes.create(data)


@router.get("/{perseguicao_id}", response_model=PerseguicaoDetalhe)
def get_perseguicao(perseguicao_id: str, perseguicoes: Perseguicoes):
    return perseguicoes.open(perseguicao_id)


@router.patch("/{perseguicao_id}", response_model=PerseguicaoDetalhe)
def update_perseguicao(perseguicao_id: str, data: PerseguicaoEditar, perseguicoes: Perseguicoes):
    return perseguicoes.update(perseguicao_id, data)


@router.delete("/{perseguicao_id}", response_model=PerseguicaoDetalhe)
def delete_perseguicao(perseguicao_id: str, perseguicoes: Perseguicoes):
    return perseguicoes.delete(perseguicao_id)


@router.post("/{perseguicao_id}/restaurar", response_model=PerseguicaoDetalhe)
def restore_perseguicao(perseguicao_id: str, perseguicoes: Perseguicoes):
    return perseguicoes.restore(perseguicao_id)


@router.post("/{perseguicao_id}/participantes", response_model=PerseguicaoDetalhe)
def add_participante(perseguicao_id: str, data: CorredorNovo, perseguicoes: Perseguicoes):
    return perseguicoes.join(perseguicao_id, data)


@router.patch("/{perseguicao_id}/participantes/{corredor_id}", response_model=PerseguicaoDetalhe)
def update_participante(
    perseguicao_id: str, corredor_id: str, data: CorredorEditar, perseguicoes: Perseguicoes
):
    return perseguicoes.edit_runner(perseguicao_id, corredor_id, data)


@router.delete("/{perseguicao_id}/participantes/{corredor_id}", response_model=PerseguicaoDetalhe)
def remove_participante(perseguicao_id: str, corredor_id: str, perseguicoes: Perseguicoes):
    return perseguicoes.remove_runner(perseguicao_id, corredor_id)


@router.post("/{perseguicao_id}/turno", response_model=PerseguicaoDetalhe)
def play_turno(perseguicao_id: str, data: TurnoDePerseguicao, perseguicoes: Perseguicoes):
    return perseguicoes.turn(perseguicao_id, data)


@router.post("/{perseguicao_id}/fuga", response_model=PerseguicaoDetalhe)
def try_fuga(perseguicao_id: str, data: TentarFuga, perseguicoes: Perseguicoes):
    return perseguicoes.escape(perseguicao_id, data)


@router.post("/{perseguicao_id}/desfazer", response_model=PerseguicaoDetalhe)
def undo_perseguicao(perseguicao_id: str, perseguicoes: Perseguicoes):
    return perseguicoes.undo(perseguicao_id)
