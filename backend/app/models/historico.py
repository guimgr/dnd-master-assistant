from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, UtcDateTime, utc_now


class Historico(IdMixin, Base):
    """Registro das alterações. Edições seguidas dos mesmos campos dividem uma linha (D-44)."""

    __tablename__ = "historico"
    __table_args__ = (Index(None, "entidade", "entidade_id"),)

    entidade: Mapped[str] = mapped_column(String(40))
    entidade_id: Mapped[str] = mapped_column(String(36))
    acao: Mapped[str] = mapped_column(String(20))
    antes: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    depois: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    criado_em: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
