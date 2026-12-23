from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models import Base, Campanha, Historico


def record(
    session: Session, item: Base, acao: str, antes: dict[str, Any], depois: dict[str, Any]
) -> None:
    session.add(
        Historico(
            entidade=item.__tablename__, entidade_id=item.id, acao=acao, antes=antes, depois=depois
        )
    )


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
