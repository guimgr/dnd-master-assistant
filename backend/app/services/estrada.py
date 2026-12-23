from typing import Any

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Campanha, Perseguicao, Viagem
from app.models.base import utc_now
from app.schemas.estrada import CriarNaCampanha, ResumoDeEstrada
from app.services.registro import active_campaign, record

Linha = Viagem | Perseguicao


class EstradaStore:
    """O que viagens e perseguições têm em comum: nome, campanha, estado em JSON e lixeira."""

    def __init__(self, session: Session, model: type[Linha], estado: type, nome: str) -> None:
        self._session = session
        self._model = model
        self._empty = estado
        self._adapter = TypeAdapter(estado)
        self._name = nome

    def list(self, *, excluidos: bool) -> list[tuple[Linha, str | None]]:
        removed = self._model.excluido_em
        query = (
            select(self._model, Campanha.nome)
            .outerjoin(Campanha, Campanha.id == self._model.campanha_id)
            .where(removed.is_not(None) if excluidos else removed.is_(None))
            .order_by(self._model.atualizado_em.desc())
        )
        return [(row[0], row[1]) for row in self._session.execute(query)]

    def create(self, data: CriarNaCampanha, estado: Any = None) -> Linha:
        if data.campanha_id:
            active_campaign(self._session, data.campanha_id)
        state = self.dump(estado or self._empty())
        item = self._model(nome=data.nome, campanha_id=data.campanha_id, estado=state)
        self._session.add(item)
        self._session.flush()
        record(self._session, item, "criar", {}, {"nome": data.nome})
        return item

    def rename(self, item: Linha, sent: dict[str, Any]) -> None:
        """Tira de `sent` o nome e a campanha, e grava os dois."""
        if "campanha_id" in sent:
            if campanha_id := sent.pop("campanha_id"):
                active_campaign(self._session, campanha_id)
            item.campanha_id = campanha_id
        if nome := sent.pop("nome", None):
            item.nome = nome

    def delete(self, item_id: str) -> Linha:
        item = self.get_active(item_id)
        item.excluido_em = utc_now()
        record(self._session, item, "excluir", {}, {})
        self._session.flush()
        return item

    def restore(self, item_id: str) -> Linha:
        item = self.find(item_id)
        if item.excluido_em is None:
            raise ConflictError(f"Esta {self._name} não está na lixeira.")
        item.excluido_em = None
        record(self._session, item, "restaurar", {}, {})
        self._session.flush()
        return item

    def find(self, item_id: str) -> Linha:
        item = self._session.get(self._model, item_id)
        if item is None:
            raise NotFoundError(f"{self._name.capitalize()} não encontrada.")
        return item

    def get_active(self, item_id: str) -> Linha:
        item = self.find(item_id)
        if item.excluido_em is not None:
            raise ConflictError(f"Esta {self._name} está na lixeira. Restaure-a antes de alterar.")
        return item

    def load(self, item: Linha) -> Any:
        return self._adapter.validate_python(item.estado)

    def dump(self, state: Any) -> dict[str, Any]:
        return self._adapter.dump_python(state, mode="json")

    def save(self, item: Linha, state: Any) -> None:
        item.estado = self.dump(state)
        self._session.flush()

    def summary(self, item: Linha, situacao: str, campanha: str | None = None) -> ResumoDeEstrada:
        if campanha is None and item.campanha_id:
            campanha = self._session.get(Campanha, item.campanha_id).nome
        return ResumoDeEstrada(
            id=item.id, nome=item.nome, campanha_id=item.campanha_id, campanha=campanha,
            situacao=situacao, atualizado_em=item.atualizado_em, excluido_em=item.excluido_em,
        )  # fmt: skip
