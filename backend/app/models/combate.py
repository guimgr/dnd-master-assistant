from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin, UtcDateTime, utc_now


class Combate(IdMixin, TimestampMixin, Base):
    """O estado não é gravado: resulta dos eventos ativos, aplicados em ordem (D-06)."""

    __tablename__ = "combate"

    nome: Mapped[str] = mapped_column(String(120))
    campanha_id: Mapped[str | None] = mapped_column(ForeignKey("campanha.id"), index=True)
    # Resumo para a lista, atualizado a cada evento.
    situacao: Mapped[str] = mapped_column(String(20), default="preparacao")
    rodada: Mapped[int] = mapped_column(default=0)
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)


class CombateEvento(Base):
    __tablename__ = "combate_evento"

    combate_id: Mapped[str] = mapped_column(ForeignKey("combate.id"), primary_key=True)
    sequencia: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(String(30))
    dados: Mapped[dict[str, Any]] = mapped_column(JSON)
    # ativo, desfeito (pode voltar) ou descartado (a pessoa desfez e seguiu por outro caminho)
    situacao: Mapped[str] = mapped_column(String(20), default="ativo")
    criado_em: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
