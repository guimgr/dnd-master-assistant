import re
from collections.abc import Iterator
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Criatura, Historico
from app.models.base import utc_now
from app.rules_engine.batalha import TIPOS_DE_DANO
from app.rules_engine.catalogo import Catalogo, Registro
from app.schemas.combate import CriaturaDados, CriaturaDetalhe

PV_COM_DADOS = re.compile(r"^(\d+) \(\d+d\d+[^)]*\)$")
INICIATIVA = re.compile(r"^([+\-−–]?)(\d+)")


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
        for record in self._catalogo.listar("criatura"):
            if found := _from_book(record):
                yield found

    def open(self, chave: str) -> CriaturaDetalhe:
        record = self._catalogo.abrir(chave, "criatura")
        if record and (found := _from_book(record)):
            return found
        return _detail(self._get_active(chave))

    def create(self, data: CriaturaDados) -> CriaturaDetalhe:
        criatura = Criatura(nome=data.nome, dados=data.model_dump(mode="json"))
        self._session.add(criatura)
        self._session.flush()
        self._record(criatura, "criar", {}, criatura.dados)
        return _detail(criatura)

    def update(self, criatura_id: str, data: CriaturaDados) -> CriaturaDetalhe:
        criatura = self._get_active(criatura_id)
        new = data.model_dump(mode="json")
        if new != criatura.dados:
            self._record(criatura, "editar", criatura.dados, new)
            criatura.nome, criatura.dados = data.nome, new
            self._session.flush()
        return _detail(criatura)

    def delete(self, criatura_id: str) -> CriaturaDetalhe:
        """Move para a lixeira. Combates que já usam a criatura não mudam."""
        criatura = self._get_active(criatura_id)
        criatura.excluido_em = utc_now()
        self._record(criatura, "excluir", {}, {})
        self._session.flush()
        return _detail(criatura)

    def restore(self, criatura_id: str) -> CriaturaDetalhe:
        criatura = self._session.get(Criatura, criatura_id)
        if criatura is None:
            raise NotFoundError("Criatura não encontrada.")
        if criatura.excluido_em is None:
            raise ConflictError("Esta criatura não está na lixeira.")
        criatura.excluido_em = None
        self._record(criatura, "restaurar", {}, {})
        self._session.flush()
        return _detail(criatura)

    def _get_active(self, criatura_id: str) -> Criatura:
        criatura = self._session.get(Criatura, criatura_id)
        if criatura is None:
            raise NotFoundError("Criatura não encontrada.")
        if criatura.excluido_em is not None:
            raise ConflictError("Esta criatura está na lixeira.")
        return criatura

    def _record(
        self, criatura: Criatura, acao: str, antes: dict[str, Any], depois: dict[str, Any]
    ) -> None:
        self._session.add(
            Historico(
                entidade="criatura", entidade_id=criatura.id, acao=acao, antes=antes, depois=depois
            )
        )


def _detail(criatura: Criatura) -> CriaturaDetalhe:
    return CriaturaDetalhe(
        chave=criatura.id,
        ref=None,
        dados=CriaturaDados(**criatura.dados),
        excluido_em=criatura.excluido_em,
    )


def _from_book(record: Registro) -> CriaturaDetalhe | None:
    """Só as que têm números prontos. As convocadas dependem de quem as chamou."""
    data = record.dados
    hit_points = PV_COM_DADOS.match(data["pontos_vida"])
    if record.rejeitado or not hit_points or not data["classe_armadura"].isdigit():
        return None
    details = data["detalhes"]
    attributes = ", ".join(
        f"{name} {item['valor']} ({_signed(item['modificador'])}, "
        f"salv. {_signed(item['salvaguarda'])})"
        for name, item in data["atributos"].items()
    )
    lines = [attributes, *(f"{name}: {text}" for name, text in details.items())]
    return CriaturaDetalhe(
        chave=record.chave,
        ref=record.ref,
        dados=CriaturaDados(
            nome=record.nome,
            classe_armadura=int(data["classe_armadura"]),
            pv_maximo=int(hit_points[1]),
            bonus_iniciativa=_initiative(data["iniciativa"]),
            xp=data["xp"] or 0,
            nivel_desafio=data["nivel_desafio"] or "",
            deslocamento=data["deslocamento"],
            resistencias=_defenses(details.get("Resistências", "")),
            vulnerabilidades=_defenses(details.get("Vulnerabilidades", "")),
            imunidades=_defenses(details.get("Imunidades", "")),
            acoes=data["acoes"],
            detalhes="\n".join(lines),
        ),
    )


def _defenses(text: str) -> list[str]:
    """Separa por vírgula. O que traz condição entre parênteses fica só no texto."""
    items = [item.strip() for item in re.split(r"[,;]", text)]
    return [item for item in items if item and "(" not in item]


def _initiative(text: str | None) -> int:
    found = INICIATIVA.match(text or "")
    if not found:
        return 0
    return int(found[2]) * (-1 if found[1] in ("-", "−", "–") else 1)


def _signed(value: int) -> str:
    return f"{value:+d}"


def known_defenses(names: list[str]) -> list[str]:
    """Os nomes que o dano consegue conferir."""
    return [name for name in names if name in TIPOS_DE_DANO]
