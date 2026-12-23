from datetime import datetime
from typing import Any

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin, UtcDateTime


class Homebrew(IdMixin, TimestampMixin, Base):
    """Conteúdo criado pela mesa. O registro do livro nunca é alterado."""

    __tablename__ = "homebrew"

    categoria: Mapped[str] = mapped_column(String(30), index=True)
    nome: Mapped[str] = mapped_column(String(120))
    conteudo: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # Chave do registro do livro que serviu de base, se houve um.
    derivado_de: Mapped[str | None] = mapped_column(String(160), default=None)
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)
