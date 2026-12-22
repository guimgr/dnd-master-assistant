"""Banco dos livros. É recriado a cada importação e aberto só para leitura pelo aplicativo."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, MetaData, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.models.base import UtcDateTime

# Muda sempre que o formato muda. Um banco de outra versão precisa de nova importação.
SCHEMA_VERSION = 1

# Texto pesquisável de seções e registros. "tipo" e "referencia" apontam para a linha de origem.
SEARCH_TABLE = """
CREATE VIRTUAL TABLE busca USING fts5(
    titulo, texto, tipo UNINDEXED, referencia UNINDEXED, livro_codigo UNINDEXED,
    categoria UNINDEXED, tokenize = "unicode61 remove_diacritics 2"
)
"""


class KnowledgeBase(DeclarativeBase):
    metadata = MetaData()


class Livro(KnowledgeBase):
    __tablename__ = "livro"

    codigo: Mapped[str] = mapped_column(String(10), primary_key=True)
    titulo: Mapped[str] = mapped_column(String(120))
    edicao: Mapped[str] = mapped_column(String(20))
    origem_traducao: Mapped[str] = mapped_column(String(40))
    sha256: Mapped[str] = mapped_column(String(64))
    paginas: Mapped[int]
    deslocamento_pagina: Mapped[int]
    versao_extrator: Mapped[str] = mapped_column(String(20))
    importado_em: Mapped[datetime] = mapped_column(UtcDateTime)
    relatorio: Mapped[dict[str, Any]] = mapped_column(JSON)


class Pagina(KnowledgeBase):
    __tablename__ = "pagina"

    livro_codigo: Mapped[str] = mapped_column(ForeignKey("livro.codigo"), primary_key=True)
    pagina_pdf: Mapped[int] = mapped_column(primary_key=True)
    pagina_impressa: Mapped[int | None]
    metodo: Mapped[str] = mapped_column(String(20))
    texto: Mapped[str] = mapped_column(Text)


class Secao(KnowledgeBase):
    __tablename__ = "secao"

    id: Mapped[int] = mapped_column(primary_key=True)
    livro_codigo: Mapped[str] = mapped_column(ForeignKey("livro.codigo"), index=True)
    secao_mae_id: Mapped[int | None] = mapped_column(ForeignKey("secao.id"), index=True)
    titulo: Mapped[str] = mapped_column(String(200))
    nivel: Mapped[int]
    ordem: Mapped[int]
    pagina_impressa: Mapped[int]
    pagina_impressa_fim: Mapped[int]
    blocos: Mapped[list[dict[str, Any]]] = mapped_column(JSON)


class Registro(KnowledgeBase):
    __tablename__ = "registro"

    chave: Mapped[str] = mapped_column(String(120), primary_key=True)
    livro_codigo: Mapped[str] = mapped_column(ForeignKey("livro.codigo"), index=True)
    categoria: Mapped[str] = mapped_column(String(30), index=True)
    nome: Mapped[str] = mapped_column(String(160))
    nome_normalizado: Mapped[str] = mapped_column(String(160), index=True)
    secao_id: Mapped[int | None] = mapped_column(ForeignKey("secao.id"))
    pagina_impressa: Mapped[int]
    pagina_pdf: Mapped[int]
    natureza: Mapped[str] = mapped_column(String(20))
    conteudo: Mapped[dict[str, Any]] = mapped_column(JSON)
    blocos: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    # Muda quando o conteúdo muda, para que uma revisão antiga não valha para um texto novo.
    impressao_digital: Mapped[str] = mapped_column(String(64))
    status_validacao: Mapped[str] = mapped_column(String(20), index=True)


class Pendencia(KnowledgeBase):
    """Checagem automática que falhou."""

    __tablename__ = "pendencia"

    id: Mapped[int] = mapped_column(primary_key=True)
    registro_chave: Mapped[str] = mapped_column(ForeignKey("registro.chave"), index=True)
    campo: Mapped[str] = mapped_column(String(60))
    valor_lido: Mapped[str] = mapped_column(Text)
    valor_esperado: Mapped[str] = mapped_column(Text)
