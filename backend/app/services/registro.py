from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models import Base, Campanha, Historico
from app.models.base import utc_now

GROUP_EDITS = timedelta(minutes=5)


def record(
    session: Session, item: Base, acao: str, antes: dict[str, Any], depois: dict[str, Any]
) -> None:
    """Grava a mudança. Edições seguidas dos mesmos campos ficam em uma linha só.

    A tela salva a cada pausa de quem digita. Sem juntar, uma nota longa ocuparia de novo o seu
    tamanho inteiro a cada frase. O valor de antes é sempre o da primeira edição do grupo.
    """
    last = session.scalars(
        select(Historico)
        .where(Historico.entidade == item.__tablename__, Historico.entidade_id == item.id)
        .order_by(Historico.criado_em.desc())
        .limit(1)
    ).first()
    if (
        acao == "editar"
        and last is not None
        and last.acao == acao
        and _fields(last.depois) == _fields(depois)
        and utc_now() - last.criado_em < GROUP_EDITS
    ):
        last.depois = depois
        return
    session.add(
        Historico(
            entidade=item.__tablename__, entidade_id=item.id, acao=acao, antes=antes, depois=depois
        )
    )


def _fields(values: dict[str, Any]) -> set[tuple[str, ...]]:
    """Os campos de uma mudança. Na ficha, contam os campos de dentro."""
    return {
        (field, *sorted(value)) if isinstance(value, dict) else (field,)
        for field, value in values.items()
    }


def apply_changes(session: Session, item: Base, values: dict[str, Any]) -> None:
    """Muda só o que é diferente e guarda o valor anterior no histórico."""
    changes = {field: value for field, value in values.items() if getattr(item, field) != value}
    if not changes:
        return
    record(session, item, "editar", {field: getattr(item, field) for field in changes}, changes)
    for field, value in changes.items():
        setattr(item, field, value)
    session.flush()


def active_campaign(session: Session, campanha_id: str) -> Campanha:
    campanha = session.get(Campanha, campanha_id)
    if campanha is None or campanha.excluido_em is not None:
        raise NotFoundError("Campanha não encontrada.")
    return campanha
