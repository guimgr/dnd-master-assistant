from typing import Any

from sqlalchemy import JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin


class Revisao(IdMixin, TimestampMixin, Base):
    """Decisão da pessoa sobre um registro dos livros. Vale só para o conteúdo que ela viu."""

    __tablename__ = "revisao"

    registro_chave: Mapped[str] = mapped_column(String(120), unique=True)
    impressao_digital: Mapped[str] = mapped_column(String(64))
    decisao: Mapped[str] = mapped_column(String(20))
    observacao: Mapped[str] = mapped_column(Text, default="")


class Correcao(IdMixin, TimestampMixin, Base):
    """Correção de um campo. O registro do livro continua como foi lido."""

    __tablename__ = "correcao"
    __table_args__ = (UniqueConstraint("registro_chave", "campo"),)

    registro_chave: Mapped[str] = mapped_column(String(120))
    campo: Mapped[str] = mapped_column(String(160))
    valor_original: Mapped[Any] = mapped_column(JSON)
    valor_corrigido: Mapped[Any] = mapped_column(JSON)
    motivo: Mapped[str] = mapped_column(Text, default="")
