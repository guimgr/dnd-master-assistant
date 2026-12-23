from collections.abc import Iterator

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Criatura
from app.models.base import utc_now
from app.rules_engine.catalogo import Catalogo
from app.schemas.combate import CriaturaDados, CriaturaDetalhe
from app.services.bestiario import from_book, unique
from app.services.registro import record


class CriaturaService:
    """Criaturas dos livros importados e as que a pessoa digitou."""

    def __init__(self, session: Session, catalogo: Catalogo) -> None:
        self._session = session
        self._catalogo = catalogo

    def list(self, *, excluidas: bool = False) -> list[CriaturaDetalhe]:
        removed = Criatura.excluido_em
        own = self._session.scalars(
            select(Criatura)
            .where(removed.is_not(None) if excluidas else removed.is_(None))
            .order_by(Criatura.nome)
        )
        return [*(_detail(item) for item in own), *([] if excluidas else self._from_books())]

    def _from_books(self) -> Iterator[CriaturaDetalhe]:
        for entry in unique(self._catalogo.listar("criatura")):
            if found := from_book(entry):
                yield found

    def open(self, chave: str) -> CriaturaDetalhe:
        record = self._catalogo.abrir(chave, "criatura")
        if record and (found := from_book(record)):
            return found
        return _detail(self._get_active(chave))

    def create(self, data: CriaturaDados) -> CriaturaDetalhe:
        criatura = Criatura(nome=data.nome, dados=data.model_dump(mode="json"))
        self._session.add(criatura)
        self._session.flush()
        record(self._session, criatura, "criar", {}, criatura.dados)
        return _detail(criatura)

    def update(self, criatura_id: str, data: CriaturaDados) -> CriaturaDetalhe:
        criatura = self._get_active(criatura_id)
        new = data.model_dump(mode="json")
        if new != criatura.dados:
            record(self._session, criatura, "editar", criatura.dados, new)
            criatura.nome, criatura.dados = data.nome, new
            self._session.flush()
        return _detail(criatura)

    def delete(self, criatura_id: str) -> CriaturaDetalhe:
        """Move para a lixeira. Combates que já usam a criatura não mudam."""
        criatura = self._get_active(criatura_id)
        criatura.excluido_em = utc_now()
        record(self._session, criatura, "excluir", {}, {})
        self._session.flush()
        return _detail(criatura)

    def restore(self, criatura_id: str) -> CriaturaDetalhe:
        criatura = self._session.get(Criatura, criatura_id)
        if criatura is None:
            raise NotFoundError("Criatura não encontrada.")
        if criatura.excluido_em is None:
            raise ConflictError("Esta criatura não está na lixeira.")
        criatura.excluido_em = None
        record(self._session, criatura, "restaurar", {}, {})
        self._session.flush()
        return _detail(criatura)

    def _get_active(self, criatura_id: str) -> Criatura:
        criatura = self._session.get(Criatura, criatura_id)
        if criatura is None:
            raise NotFoundError("Criatura não encontrada.")
        if criatura.excluido_em is not None:
            raise ConflictError("Esta criatura está na lixeira.")
        return criatura


def _detail(criatura: Criatura) -> CriaturaDetalhe:
    return CriaturaDetalhe(
        chave=criatura.id,
        ref=None,
        dados=CriaturaDados(**criatura.dados),
        excluido_em=criatura.excluido_em,
    )
