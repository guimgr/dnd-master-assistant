from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Campanha


class CampanhaRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list(self, *, excluidas: bool) -> list[Campanha]:
        condition = (
            Campanha.excluido_em.is_not(None) if excluidas else Campanha.excluido_em.is_(None)
        )
        query = select(Campanha).where(condition).order_by(Campanha.atualizado_em.desc())
        return [*self._session.scalars(query)]

    def get(self, campanha_id: str) -> Campanha | None:
        return self._session.get(Campanha, campanha_id)

    def add(self, campanha: Campanha) -> Campanha:
        self._session.add(campanha)
        self._session.flush()
        return campanha
