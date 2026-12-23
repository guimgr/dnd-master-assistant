import uuid

from sqlalchemy.orm import Session

from app.models import Homebrew
from app.rules_engine.catalogo import Catalogo
from app.schemas.item_magico import ItemProprio, ItemProprioDados, ItemProprioGravar
from app.schemas.personagem import ItemInventario, PersonagemDetalhe
from app.services.homebrew import HomebrewStore
from app.services.personagens import PersonagemService


class ItemProprioService:
    """Itens mágicos criados pela mesa."""

    def __init__(
        self, session: Session, catalogo: Catalogo, personagens: PersonagemService
    ) -> None:
        self._store = HomebrewStore(session, catalogo, "item_magico")
        self._personagens = personagens

    def list(self, *, excluidos: bool = False) -> list[ItemProprio]:
        return [self._detail(item) for item in self._store.list(excluidos=excluidos)]

    def create(self, data: ItemProprioGravar) -> ItemProprio:
        content = data.dados.model_dump(mode="json")
        return self._detail(self._store.create(data.nome, content, data.derivado_de))

    def update(self, item_id: str, data: ItemProprioGravar) -> ItemProprio:
        content = data.dados.model_dump(mode="json")
        return self._detail(self._store.update(item_id, data.nome, content, data.derivado_de))

    def delete(self, item_id: str) -> ItemProprio:
        return self._detail(self._store.delete(item_id))

    def restore(self, item_id: str) -> ItemProprio:
        return self._detail(self._store.restore(item_id))

    def give(self, item_id: str, personagem_id: str) -> PersonagemDetalhe:
        """Vai para o inventário sem chave do livro: o motor não calcula os efeitos dele."""
        item = self._store.get_active(item_id)
        details = ItemProprioDados(**item.conteudo)
        notes = f"Item próprio. {details.categoria}, {details.raridade.lower()}"
        if details.sintonizacao:
            notes += ", requer sintonização"
        return self._personagens.receive_item(
            personagem_id,
            ItemInventario(id=uuid.uuid4().hex[:12], nome=item.nome, notas=notes),
        )

    def _detail(self, item: Homebrew) -> ItemProprio:
        return ItemProprio(
            id=item.id, nome=item.nome, dados=ItemProprioDados(**item.conteudo),
            derivado_de=item.derivado_de, derivado_de_nome=self._store.source_name(item),
            atualizado_em=item.atualizado_em, excluido_em=item.excluido_em,
        )  # fmt: skip
