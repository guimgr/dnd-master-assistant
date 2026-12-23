from datetime import datetime
from typing import Any

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin, UtcDateTime


class Criatura(IdMixin, TimestampMixin, Base):
    """Criatura digitada pela pessoa. As dos livros ficam no banco de conhecimento."""

    __tablename__ = "criatura"

    nome: Mapped[str] = mapped_column(String(120))
    dados: Mapped[dict[str, Any]] = mapped_column(JSON)
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)
