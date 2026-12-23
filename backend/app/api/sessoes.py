from fastapi import APIRouter, status

from app.api.dependencies import Sessoes
from app.schemas.sessao import SessaoCriar, SessaoDetalhe, SessaoEditar, SessaoResumo

router = APIRouter(prefix="/sessoes", tags=["sessoes"])


@router.get("", response_model=list[SessaoResumo])
def list_sessoes(sessoes: Sessoes, campanha_id: str | None = None, excluidas: bool = False):
    return sessoes.list(campanha_id=campanha_id, excluidas=excluidas)


@router.post("", response_model=SessaoDetalhe, status_code=status.HTTP_201_CREATED)
def create_sessao(data: SessaoCriar, sessoes: Sessoes):
    return sessoes.create(data)


@router.get("/{sessao_id}", response_model=SessaoDetalhe)
def get_sessao(sessao_id: str, sessoes: Sessoes):
    return sessoes.open(sessao_id)


@router.patch("/{sessao_id}", response_model=SessaoDetalhe)
def update_sessao(sessao_id: str, data: SessaoEditar, sessoes: Sessoes):
    return sessoes.update(sessao_id, data)


@router.post(
    "/{sessao_id}/proxima", response_model=SessaoDetalhe, status_code=status.HTTP_201_CREATED
)
def create_next_sessao(sessao_id: str, sessoes: Sessoes):
    return sessoes.next(sessao_id)


@router.delete("/{sessao_id}", response_model=SessaoDetalhe)
def delete_sessao(sessao_id: str, sessoes: Sessoes):
    return sessoes.delete(sessao_id)


@router.post("/{sessao_id}/restaurar", response_model=SessaoDetalhe)
def restore_sessao(sessao_id: str, sessoes: Sessoes):
    return sessoes.restore(sessao_id)
