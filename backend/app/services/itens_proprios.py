import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Homebrew
from app.models.base import utc_now
from app.rules_engine.catalogo import Catalogo
from app.schemas.item_magico import ItemProprio, ItemProprioDados, ItemProprioGravar
from app.schemas.personagem import ItemInventario, PersonagemDetalhe
from app.services.personagens import PersonagemService
from app.services.registro import apply_changes, record

CATEGORY = "item_magico"


class ItemProprioService:
    """Itens mágicos criados pela mesa. O item do livro que serviu de base não muda."""

    def __init__(
        self, session: Session, catalogo: Catalogo, personagens: PersonagemService
    ) -> None:
        self._session = session
        self._catalogo = catalogo
        self._personagens = personagens

    def list(self, *, excluidos: bool = False) -> list[ItemProprio]:
        removed = Homebrew.excluido_em
        query = (
            select(Homebrew)
            .where(
                Homebrew.categoria == CATEGORY,
                removed.is_not(None) if excluidos else removed.is_(None),
            )
            .order_by(Homebrew.nome)
        )
        return [self._detail(item) for item in self._session.scalars(query)]

    def create(self, data: ItemProprioGravar) -> ItemProprio:
        self._check_source(data.derivado_de)
        item = Homebrew(
            categoria=CATEGORY, nome=data.nome, conteudo=data.dados.model_dump(mode="json"),
            derivado_de=data.derivado_de,
        )  # fmt: skip
        self._session.add(item)
        self._session.flush()
        record(self._session, item, "criar", {}, {"nome": item.nome, "conteudo": item.conteudo})
        return self._detail(item)

    def update(self, item_id: str, data: ItemProprioGravar) -> ItemProprio:
        item = self._get_active(item_id)
        self._check_source(data.derivado_de)
        values = {
            "nome": data.nome,
            "conteudo": data.dados.model_dump(mode="json"),
            "derivado_de": data.derivado_de,
        }
        apply_changes(self._session, item, values)
        return self._detail(item)

    def delete(self, item_id: str) -> ItemProprio:
        item = self._get_active(item_id)
        item.excluido_em = utc_now()
        record(self._session, item, "excluir", {}, {})
        self._session.flush()
        return self._detail(item)

    def restore(self, item_id: str) -> ItemProprio:
        item = self._find(item_id)
        if item.excluido_em is None:
            raise ConflictError("Este item não está na lixeira.")
        item.excluido_em = None
        record(self._session, item, "restaurar", {}, {})
        self._session.flush()
        return self._detail(item)

    def give(self, item_id: str, personagem_id: str) -> PersonagemDetalhe:
        """Vai para o inventário sem chave do livro: o motor não calcula os efeitos dele."""
        item = self._get_active(item_id)
        details = ItemProprioDados(**item.conteudo)
        notes = f"Item próprio. {details.categoria}, {details.raridade.lower()}"
        if details.sintonizacao:
            notes += ", requer sintonização"
        return self._personagens.receive_item(
            personagem_id,
            ItemInventario(id=uuid.uuid4().hex[:12], nome=item.nome, notas=notes),
        )

    def _find(self, item_id: str) -> Homebrew:
        item = self._session.get(Homebrew, item_id)
        if item is None or item.categoria != CATEGORY:
            raise NotFoundError("Item não encontrado.")
        return item

    def _get_active(self, item_id: str) -> Homebrew:
        item = self._find(item_id)
        if item.excluido_em is not None:
            raise ConflictError("Este item está na lixeira. Restaure-o antes de alterar.")
        return item

    def _check_source(self, chave: str | None) -> None:
        if chave and self._catalogo.abrir(chave, CATEGORY) is None:
            raise NotFoundError("O item do livro usado como base não foi encontrado.")

    def _detail(self, item: Homebrew) -> ItemProprio:
        return ItemProprio(
            id=item.id, nome=item.nome, dados=ItemProprioDados(**item.conteudo),
            derivado_de=item.derivado_de,
            derivado_de_nome=item.derivado_de and self._catalogo.nome(item.derivado_de),
            atualizado_em=item.atualizado_em, excluido_em=item.excluido_em,
        )  # fmt: skip
