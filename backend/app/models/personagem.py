from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin, UtcDateTime


class Personagem(IdMixin, TimestampMixin, Base):
    """Só as escolhas da pessoa e o que muda em jogo. Os números da ficha são sempre calculados."""

    __tablename__ = "personagem"

    nome: Mapped[str] = mapped_column(String(120))
    jogador: Mapped[str] = mapped_column(String(120), default="")
    campanha_id: Mapped[str | None] = mapped_column(ForeignKey("campanha.id"), index=True)
    ficha: Mapped[dict[str, Any]] = mapped_column(JSON)
    estado: Mapped[dict[str, Any]] = mapped_column(JSON)
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)
