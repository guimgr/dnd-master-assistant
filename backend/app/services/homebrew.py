from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Homebrew
from app.models.base import utc_now
from app.rules_engine.catalogo import Catalogo
from app.services.registro import apply_changes, record

Registros = list[Homebrew]


class HomebrewStore:
    """Conteúdo criado pela mesa, de uma categoria. O registro do livro que serviu de base
    não muda."""

    def __init__(self, session: Session, catalogo: Catalogo, categoria: str) -> None:
        self._session = session
        self._catalogo = catalogo
        self._category = categoria

    def list(self, *, excluidos: bool = False) -> Registros:
        removed = Homebrew.excluido_em
        query = (
            select(Homebrew)
            .where(
                Homebrew.categoria == self._category,
                removed.is_not(None) if excluidos else removed.is_(None),
            )
            .order_by(Homebrew.nome)
        )
        return [*self._session.scalars(query)]

    def create(self, nome: str, conteudo: dict[str, Any], derivado_de: str | None) -> Homebrew:
        self._check_source(derivado_de)
        item = Homebrew(
            categoria=self._category, nome=nome, conteudo=conteudo, derivado_de=derivado_de
        )
        self._session.add(item)
        self._session.flush()
        record(self._session, item, "criar", {}, {"nome": item.nome, "conteudo": item.conteudo})
        return item

    def update(
        self, item_id: str, nome: str, conteudo: dict[str, Any], derivado_de: str | None
    ) -> Homebrew:
        item = self.get_active(item_id)
        self._check_source(derivado_de)
        values = {"nome": nome, "conteudo": conteudo, "derivado_de": derivado_de}
        apply_changes(self._session, item, values)
        return item

    def delete(self, item_id: str) -> Homebrew:
        item = self.get_active(item_id)
        item.excluido_em = utc_now()
        record(self._session, item, "excluir", {}, {})
        self._session.flush()
        return item

    def restore(self, item_id: str) -> Homebrew:
        item = self._find(item_id)
        if item.excluido_em is None:
            raise ConflictError("Este item não está na lixeira.")
        item.excluido_em = None
        record(self._session, item, "restaurar", {}, {})
        self._session.flush()
        return item

    def get_active(self, item_id: str) -> Homebrew:
        item = self._find(item_id)
        if item.excluido_em is not None:
            raise ConflictError("Este item está na lixeira. Restaure-o antes de alterar.")
        return item

    def source_name(self, item: Homebrew) -> str | None:
        return item.derivado_de and self._catalogo.nome(item.derivado_de)

    def _find(self, item_id: str) -> Homebrew:
        item = self._session.get(Homebrew, item_id)
        if item is None or item.categoria != self._category:
            raise NotFoundError("Item não encontrado.")
        return item

    def _check_source(self, chave: str | None) -> None:
        if chave and self._catalogo.abrir(chave, self._category) is None:
            raise NotFoundError("O item do livro usado como base não foi encontrado.")
