from datetime import datetime
from typing import Any

from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin, UtcDateTime


class Entidade(IdMixin, TimestampMixin, Base):
    """PNJ, facção, lugar, missão, evento ou aventura de uma campanha."""

    __tablename__ = "entidade"

    campanha_id: Mapped[str] = mapped_column(ForeignKey("campanha.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(20))
    nome: Mapped[str] = mapped_column(String(120))
    # O que os jogadores leem quando a entidade está visível.
    resumo: Mapped[str] = mapped_column(Text, default="")
    # Campos próprios de cada tipo, definidos em schemas/entidade.py.
    dados: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    # Só nas facções: valor por personagem, ou "grupo" para o grupo inteiro.
    renome: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    # Só nos PNJs que andam com o grupo. Nunca aparece para os jogadores.
    lealdade: Mapped[int | None] = mapped_column(default=None)
    notas_mestre: Mapped[str] = mapped_column(Text, default="")
    visibilidade: Mapped[str] = mapped_column(String(20), default="mestre")
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)


class Relacao(IdMixin, TimestampMixin, Base):
    """Lida da origem para o destino: "Mira" "vive em" "Porto Velho"."""

    __tablename__ = "relacao"
    __table_args__ = (
        CheckConstraint("(destino_id IS NULL) <> (personagem_id IS NULL)", name="um_destino"),
    )

    campanha_id: Mapped[str] = mapped_column(ForeignKey("campanha.id"), index=True)
    origem_id: Mapped[str] = mapped_column(ForeignKey("entidade.id"), index=True)
    destino_id: Mapped[str | None] = mapped_column(ForeignKey("entidade.id"), index=True)
    personagem_id: Mapped[str | None] = mapped_column(ForeignKey("personagem.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(60))
    descricao: Mapped[str] = mapped_column(Text, default="")
    visibilidade: Mapped[str] = mapped_column(String(20), default="mestre")


class Sessao(IdMixin, TimestampMixin, Base):
    __tablename__ = "sessao"

    campanha_id: Mapped[str] = mapped_column(ForeignKey("campanha.id"), index=True)
    numero: Mapped[int]
    titulo: Mapped[str] = mapped_column(String(120), default="")
    # Data em que a mesa joga, como AAAA-MM-DD.
    data: Mapped[str] = mapped_column(String(10), default="")
    situacao: Mapped[str] = mapped_column(String(20), default="planejada")
    # Objetivos, cenas, pistas, recompensas e registro.
    dados: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # Recapitulação. É a única parte que os jogadores podem ver.
    resumo: Mapped[str] = mapped_column(Text, default="")
    notas_mestre: Mapped[str] = mapped_column(Text, default="")
    visibilidade: Mapped[str] = mapped_column(String(20), default="mestre")
    excluido_em: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None, index=True)
