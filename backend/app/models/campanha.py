from datetime import datetime

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin, UtcDateTime


class Campanha(IdMixin, TimestampMixin, Base):
    __tablename__ = "campanha"

    nome: Mapped[str] = mapped_column(String(120))
    descricao: Mapped[str] = mapped_column(Text, default="")
    cenario: Mapped[str] = mapped_column(String(120), default="")
    notas_mestre: Mapped[str] = mapped_column(Text, default="")
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)
