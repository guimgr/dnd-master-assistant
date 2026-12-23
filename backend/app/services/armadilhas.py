from sqlalchemy.orm import Session

from app.models import Homebrew
from app.rules_engine.armadilha import CONSTRUIR, REF_CONSTRUIR
from app.rules_engine.catalogo import Catalogo, Registro
from app.schemas.armadilha import (
    ArmadilhaDados,
    ArmadilhaGravar,
    ArmadilhaPropria,
    PerigoDoLivro,
    PerigosLista,
)
from app.services.homebrew import HomebrewStore

TYPES = ("armadilha", "perigo", "veneno", "contagio")


class ArmadilhaService:
    """Armadilhas, perigos, venenos e contágios do livro, e as armadilhas da mesa."""

    def __init__(self, session: Session, catalogo: Catalogo) -> None:
        self._catalogo = catalogo
        self._store = HomebrewStore(session, catalogo, "armadilha")

    def from_books(self) -> PerigosLista:
        return PerigosLista(
            itens=[
                PerigoDoLivro(
                    chave=item.chave, nome=item.nome, tipo=tipo, ref=item.ref,
                    gravidades=item.dados.get("gravidades", []), detalhe=_detail(item),
                )
                for tipo in TYPES
                for item in self._catalogo.listar(tipo)
                if not item.rejeitado
            ],
            construir=CONSTRUIR,
            ref_construir=REF_CONSTRUIR,
        )  # fmt: skip

    def list(self, *, excluidos: bool = False) -> list[ArmadilhaPropria]:
        return [self._own(item) for item in self._store.list(excluidos=excluidos)]

    def create(self, data: ArmadilhaGravar) -> ArmadilhaPropria:
        content = data.dados.model_dump(mode="json")
        return self._own(self._store.create(data.nome, content, data.derivado_de))

    def update(self, item_id: str, data: ArmadilhaGravar) -> ArmadilhaPropria:
        content = data.dados.model_dump(mode="json")
        return self._own(self._store.update(item_id, data.nome, content, data.derivado_de))

    def delete(self, item_id: str) -> ArmadilhaPropria:
        return self._own(self._store.delete(item_id))

    def restore(self, item_id: str) -> ArmadilhaPropria:
        return self._own(self._store.restore(item_id))

    def _own(self, item: Homebrew) -> ArmadilhaPropria:
        return ArmadilhaPropria(
            id=item.id, nome=item.nome, dados=ArmadilhaDados(**item.conteudo),
            derivado_de=item.derivado_de, derivado_de_nome=self._store.source_name(item),
            atualizado_em=item.atualizado_em, excluido_em=item.excluido_em,
        )  # fmt: skip


def _detail(item: Registro) -> str:
    if item.categoria == "veneno":
        return f"Veneno de {item.dados['tipo']}, {item.dados['custo']} a dose"
    return item.dados.get("gatilho", "")
