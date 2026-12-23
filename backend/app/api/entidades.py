from fastapi import APIRouter, status

from app.api.dependencies import Entidades
from app.schemas.entidade import (
    CAMPOS,
    Campo,
    EntidadeCriar,
    EntidadeDetalhe,
    EntidadeEditar,
    EntidadeResumo,
    MudarLealdade,
    RelacaoCriar,
    RelacaoDetalhe,
    RelacaoEditar,
    Tipo,
    VisaoJogadores,
)

router = APIRouter(tags=["entidades"])


@router.get("/entidades", response_model=list[EntidadeResumo])
def list_entidades(
    entidades: Entidades,
    campanha_id: str | None = None,
    tipo: Tipo | None = None,
    excluidas: bool = False,
):
    return entidades.list(campanha_id=campanha_id, tipo=tipo, excluidas=excluidas)


@router.get("/entidades/campos", response_model=dict[Tipo, list[Campo]])
def list_campos():
    return CAMPOS


@router.post("/entidades", response_model=EntidadeDetalhe, status_code=status.HTTP_201_CREATED)
def create_entidade(data: EntidadeCriar, entidades: Entidades):
    return entidades.create(data)


@router.get("/entidades/{entidade_id}", response_model=EntidadeDetalhe)
def get_entidade(entidade_id: str, entidades: Entidades):
    return entidades.open(entidade_id)


@router.patch("/entidades/{entidade_id}", response_model=EntidadeDetalhe)
def update_entidade(entidade_id: str, data: EntidadeEditar, entidades: Entidades):
    return entidades.update(entidade_id, data)


@router.delete("/entidades/{entidade_id}", response_model=EntidadeDetalhe)
def delete_entidade(entidade_id: str, entidades: Entidades):
    return entidades.delete(entidade_id)


@router.post("/entidades/{entidade_id}/restaurar", response_model=EntidadeDetalhe)
def restore_entidade(entidade_id: str, entidades: Entidades):
    return entidades.restore(entidade_id)


@router.post("/entidades/{entidade_id}/lealdade", response_model=EntidadeDetalhe)
def change_loyalty(entidade_id: str, data: MudarLealdade, entidades: Entidades):
    return entidades.change_loyalty(entidade_id, data)


@router.post("/relacoes", response_model=EntidadeDetalhe, status_code=status.HTTP_201_CREATED)
def create_relacao(data: RelacaoCriar, entidades: Entidades):
    """Devolve a origem da relação."""
    return entidades.relate(data)


@router.patch("/relacoes/{relacao_id}", response_model=RelacaoDetalhe)
def update_relacao(relacao_id: str, data: RelacaoEditar, entidades: Entidades):
    return entidades.update_relation(relacao_id, data)


@router.delete("/relacoes/{relacao_id}")
def delete_relacao(relacao_id: str, entidades: Entidades) -> dict[str, bool]:
    entidades.unrelate(relacao_id)
    return {"ok": True}


@router.get("/campanhas/{campanha_id}/jogadores", response_model=VisaoJogadores)
def view_for_players(campanha_id: str, entidades: Entidades):
    """Só o que os jogadores podem ver."""
    return entidades.for_players(campanha_id)
