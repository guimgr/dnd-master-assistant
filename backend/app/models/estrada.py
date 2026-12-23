from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin, UtcDateTime


class Viagem(IdMixin, TimestampMixin, Base):
    __tablename__ = "viagem"

    campanha_id: Mapped[str | None] = mapped_column(ForeignKey("campanha.id"), index=True)
    nome: Mapped[str] = mapped_column(String(120))
    # Viajantes, estágios e suprimentos. A forma está em rules_engine/viagem.py.
    estado: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)


class Perseguicao(IdMixin, TimestampMixin, Base):
    __tablename__ = "perseguicao"

    campanha_id: Mapped[str | None] = mapped_column(ForeignKey("campanha.id"), index=True)
    nome: Mapped[str] = mapped_column(String(120))
    # Participantes, rodada e registro. A forma está em rules_engine/perseguicao.py.
    estado: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # Estados antes das últimas ações, para desfazer.
    anteriores: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)
