from typing import Any

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin


class Calendario(IdMixin, TimestampMixin, Base):
    """O tempo de uma campanha. Cada uma tem no máximo um."""

    __tablename__ = "calendario"

    campanha_id: Mapped[str] = mapped_column(ForeignKey("campanha.id"), unique=True)
    # Meses, semana, luas, data de hoje e datas marcadas. Ver rules_engine/calendario.py.
    estado: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
