from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Campanha, Historico
from app.models.base import utc_now
from app.repositories.campanhas import CampanhaRepository
from app.schemas.campanha import CampanhaCriar, CampanhaEditar


class CampanhaService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._campanhas = CampanhaRepository(session)

    def list(self, *, excluidas: bool = False) -> list[Campanha]:
        return self._campanhas.list(excluidas=excluidas)

    def get(self, campanha_id: str) -> Campanha:
        campanha = self._campanhas.get(campanha_id)
        if campanha is None:
            raise NotFoundError("Campanha não encontrada.")
        return campanha

    def create(self, data: CampanhaCriar) -> Campanha:
        campanha = self._campanhas.add(Campanha(**data.model_dump()))
        self._record(campanha, "criar", {}, data.model_dump())
        return campanha

    def update(self, campanha_id: str, data: CampanhaEditar) -> Campanha:
        campanha = self._get_active(campanha_id)
        changes = {
            field: value
            for field, value in data.model_dump(exclude_unset=True).items()
            if getattr(campanha, field) != value
        }
        if not changes:
            return campanha
        before = {field: getattr(campanha, field) for field in changes}
        for field, value in changes.items():
            setattr(campanha, field, value)
        self._record(campanha, "editar", before, changes)
        self._session.flush()
        return campanha

    def delete(self, campanha_id: str) -> Campanha:
        """Move para a lixeira. Nada é apagado do banco."""
        campanha = self._get_active(campanha_id)
        campanha.excluido_em = utc_now()
        self._record(campanha, "excluir", {}, {})
        self._session.flush()
        return campanha

    def restore(self, campanha_id: str) -> Campanha:
        campanha = self.get(campanha_id)
        if campanha.excluido_em is None:
            raise ConflictError("Esta campanha não está na lixeira.")
        campanha.excluido_em = None
        self._record(campanha, "restaurar", {}, {})
        self._session.flush()
        return campanha

    def _get_active(self, campanha_id: str) -> Campanha:
        campanha = self.get(campanha_id)
        if campanha.excluido_em is not None:
            raise ConflictError("Esta campanha está na lixeira. Restaure-a antes de alterar.")
        return campanha

    def _record(
        self, campanha: Campanha, acao: str, antes: dict[str, Any], depois: dict[str, Any]
    ) -> None:
        self._session.add(
            Historico(
                entidade="campanha",
                entidade_id=campanha.id,
                acao=acao,
                antes=antes,
                depois=depois,
            )
        )
