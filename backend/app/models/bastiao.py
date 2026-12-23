from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin, UtcDateTime


class Bastiao(IdMixin, TimestampMixin, Base):
    __tablename__ = "bastiao"

    personagem_id: Mapped[str] = mapped_column(ForeignKey("personagem.id"), index=True)
    nome: Mapped[str] = mapped_column(String(120))
    descricao: Mapped[str] = mapped_column(Text, default="")
    # Instalações, obras, defensores e o que está guardado. A forma está em rules_engine/bastiao.py.
    estado: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)


class BastiaoTurno(IdMixin, TimestampMixin, Base):
    """O que foi ordenado e o que aconteceu em um turno."""

    __tablename__ = "bastiao_turno"
    __table_args__ = (UniqueConstraint("bastiao_id", "numero"),)

    bastiao_id: Mapped[str] = mapped_column(ForeignKey("bastiao.id"), index=True)
    numero: Mapped[int]
    dias: Mapped[int]
    zelar: Mapped[bool]
    # O personagem não deu ordem nenhuma, nem a distância.
    ausente: Mapped[bool]
    ordens: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    resultados: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    eventos: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    custo_pc: Mapped[int] = mapped_column(default=0)
    renda_pc: Mapped[int] = mapped_column(default=0)
    notas: Mapped[str] = mapped_column(Text, default="")
