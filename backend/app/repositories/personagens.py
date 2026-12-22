from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Campanha, Personagem


class PersonagemRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list(self, *, excluidos: bool) -> list[tuple[Personagem, str | None]]:
        """Personagens com o nome da campanha. Campanha na lixeira não aparece."""
        condition = (
            Personagem.excluido_em.is_not(None) if excluidos else Personagem.excluido_em.is_(None)
        )
        query = (
            select(Personagem, Campanha.nome)
            .outerjoin(
                Campanha,
                (Campanha.id == Personagem.campanha_id) & Campanha.excluido_em.is_(None),
            )
            .where(condition)
            .order_by(Personagem.atualizado_em.desc())
        )
        return [(personagem, campanha) for personagem, campanha in self._session.execute(query)]

    def get(self, personagem_id: str) -> Personagem | None:
        return self._session.get(Personagem, personagem_id)

    def add(self, personagem: Personagem) -> Personagem:
        self._session.add(personagem)
        self._session.flush()
        return personagem
