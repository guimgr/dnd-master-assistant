from fastapi import APIRouter, status

from app.api.dependencies import Bastioes
from app.schemas.bastiao import (
    Ampliar,
    BastiaoCriar,
    BastiaoDetalhe,
    BastiaoEditar,
    BastiaoResumo,
    InstalacaoDisponivel,
    InstalacaoEditar,
    InstalacaoNova,
    NotasDoTurno,
    NovaMuralha,
    OrdemDada,
    Reivindicar,
    ResponderEvento,
    TurnoNovo,
)

router = APIRouter(prefix="/bastioes", tags=["bastiões"])


@router.get("", response_model=list[BastiaoResumo])
def list_bastioes(bastioes: Bastioes, excluidos: bool = False):
    return bastioes.list(excluidos=excluidos)


@router.get("/disponiveis/{personagem_id}", response_model=list[InstalacaoDisponivel])
def list_disponiveis(personagem_id: str, bastioes: Bastioes):
    return bastioes.available(personagem_id)


@router.post("", response_model=BastiaoDetalhe, status_code=status.HTTP_201_CREATED)
def create_bastiao(data: BastiaoCriar, bastioes: Bastioes):
    return bastioes.create(data)


@router.get("/{bastiao_id}", response_model=BastiaoDetalhe)
def get_bastiao(bastiao_id: str, bastioes: Bastioes):
    return bastioes.open(bastiao_id)


@router.patch("/{bastiao_id}", response_model=BastiaoDetalhe)
def update_bastiao(bastiao_id: str, data: BastiaoEditar, bastioes: Bastioes):
    return bastioes.update(bastiao_id, data)


@router.delete("/{bastiao_id}", response_model=BastiaoDetalhe)
def delete_bastiao(bastiao_id: str, bastioes: Bastioes):
    return bastioes.delete(bastiao_id)


@router.post("/{bastiao_id}/restaurar", response_model=BastiaoDetalhe)
def restore_bastiao(bastiao_id: str, bastioes: Bastioes):
    return bastioes.restore(bastiao_id)


@router.post("/{bastiao_id}/instalacoes", response_model=BastiaoDetalhe)
def add_instalacao(bastiao_id: str, data: InstalacaoNova, bastioes: Bastioes):
    return bastioes.add_facility(bastiao_id, data)


@router.patch("/{bastiao_id}/instalacoes/{instalacao_id}", response_model=BastiaoDetalhe)
def edit_instalacao(
    bastiao_id: str, instalacao_id: str, data: InstalacaoEditar, bastioes: Bastioes
):
    return bastioes.edit_facility(bastiao_id, instalacao_id, data)


@router.delete("/{bastiao_id}/instalacoes/{instalacao_id}", response_model=BastiaoDetalhe)
def remove_instalacao(bastiao_id: str, instalacao_id: str, bastioes: Bastioes):
    return bastioes.remove_facility(bastiao_id, instalacao_id)


@router.post("/{bastiao_id}/instalacoes/{instalacao_id}/ampliar", response_model=BastiaoDetalhe)
def enlarge_instalacao(bastiao_id: str, instalacao_id: str, data: Ampliar, bastioes: Bastioes):
    return bastioes.enlarge(bastiao_id, instalacao_id, data)


@router.delete("/{bastiao_id}/instalacoes/{instalacao_id}/ordem", response_model=BastiaoDetalhe)
def cancel_ordem(bastiao_id: str, instalacao_id: str, bastioes: Bastioes):
    """Interrompe o trabalho. O que já foi pago não volta."""
    return bastioes.cancel_order(bastiao_id, instalacao_id)


@router.post("/{bastiao_id}/muralha", response_model=BastiaoDetalhe)
def build_muralha(bastiao_id: str, data: NovaMuralha, bastioes: Bastioes):
    return bastioes.build_wall(bastiao_id, data)


@router.delete("/{bastiao_id}/obras/{obra_id}", response_model=BastiaoDetalhe)
def cancel_obra(bastiao_id: str, obra_id: str, bastioes: Bastioes):
    return bastioes.cancel_work(bastiao_id, obra_id)


@router.post("/{bastiao_id}/guardados/{guardado_id}/reivindicar", response_model=BastiaoDetalhe)
def claim_guardado(bastiao_id: str, guardado_id: str, data: Reivindicar, bastioes: Bastioes):
    return bastioes.claim(bastiao_id, guardado_id, data.quantidade)


@router.post("/{bastiao_id}/turnos", response_model=BastiaoDetalhe)
def take_turno(bastiao_id: str, data: TurnoNovo, bastioes: Bastioes):
    return bastioes.take_turn(bastiao_id, data)


@router.post("/{bastiao_id}/orcamento", response_model=list[OrdemDada])
def quote_ordens(bastiao_id: str, data: TurnoNovo, bastioes: Bastioes):
    return bastioes.quote(bastiao_id, data)


@router.post("/{bastiao_id}/turnos/{turno_id}/evento", response_model=BastiaoDetalhe)
def answer_evento(bastiao_id: str, turno_id: str, data: ResponderEvento, bastioes: Bastioes):
    return bastioes.answer_event(bastiao_id, turno_id, data)


@router.patch("/{bastiao_id}/turnos/{turno_id}", response_model=BastiaoDetalhe)
def write_notas(bastiao_id: str, turno_id: str, data: NotasDoTurno, bastioes: Bastioes):
    return bastioes.write_notes(bastiao_id, turno_id, data)
