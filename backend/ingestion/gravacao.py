"""Grava um livro em conhecimento.db. Outros livros já importados não são tocados."""

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from sqlalchemy import create_engine, delete, insert, text
from sqlalchemy.engine import Connection

from app.models.base import utc_now
from app.models.conhecimento import (
    SCHEMA_VERSION,
    SEARCH_TABLE,
    KnowledgeBase,
    Livro,
    Pagina,
    Pendencia,
    Registro,
    Secao,
)
from app.services.busca import normalize
from ingestion import __version__
from ingestion.estrutura import Section, export_blocks, to_text
from ingestion.livro import Book
from ingestion.registro import Record
from ingestion.texto import plain

# Reserva uma faixa de identificadores por livro, para que não mudem ao importar outro.
SECTION_BASE = {"phb": 100_000, "dmg": 200_000, "mm": 300_000}


def save(book: Book, sha256: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and _schema_version(path) != SCHEMA_VERSION:
        # Formato antigo: o conteúdo vem todo dos PDFs, e as revisões ficam em campanhas.db.
        path.unlink()
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    try:
        if _schema_version(path) != SCHEMA_VERSION:
            with engine.begin() as connection:
                KnowledgeBase.metadata.create_all(connection)
                connection.execute(text(SEARCH_TABLE))
                connection.execute(text(f"PRAGMA user_version = {SCHEMA_VERSION}"))
        with engine.begin() as connection:
            _remove(connection, book.code)
            _insert(connection, book, sha256)
    finally:
        engine.dispose()


def _schema_version(path: Path) -> int:
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute("PRAGMA user_version").fetchone()[0]


def _remove(connection: Connection, code: str) -> None:
    connection.execute(delete(Pendencia).where(Pendencia.registro_chave.startswith(f"{code}:")))
    connection.execute(text("DELETE FROM busca WHERE livro_codigo = :code"), {"code": code})
    for model in (Registro, Secao, Pagina):
        connection.execute(delete(model).where(model.livro_codigo == code))
    connection.execute(delete(Livro).where(Livro.codigo == code))


def _insert(connection: Connection, book: Book, sha256: str) -> None:
    counts: dict[str, int] = {}
    for record in book.records:
        counts[record.category] = counts.get(record.category, 0) + 1
    connection.execute(
        insert(Livro).values(
            codigo=book.code,
            titulo=book.title,
            edicao=book.edition,
            origem_traducao=book.translation,
            sha256=sha256,
            paginas=len(book.pages),
            deslocamento_pagina=book.page_offset,
            versao_extrator=__version__,
            importado_em=utc_now(),
            relatorio={"registros": counts, "problemas": book.problems, "acao": book.action},
        )
    )
    connection.execute(
        insert(Pagina),
        [
            {
                "livro_codigo": book.code,
                "pagina_pdf": page.number,
                "pagina_impressa": page.printed,
                "metodo": page.method,
                "texto": page.text,
            }
            for page in book.pages
        ],
    )
    sections = {
        section: SECTION_BASE[book.code] + index
        for index, section in enumerate(book.root.walk())
        if index
    }
    connection.execute(
        insert(Secao),
        [
            {
                "id": number,
                "livro_codigo": book.code,
                "secao_mae_id": sections.get(section.parent),
                "titulo": section.title,
                "nivel": section.level,
                "ordem": number,
                "pagina_impressa": section.page - book.page_offset,
                "pagina_impressa_fim": section.page_end - book.page_offset,
                "blocos": _dump(section.blocks),
            }
            for section, number in sections.items()
        ],
    )
    connection.execute(
        insert(Registro), [_record_row(record, book, sections) for record in book.records]
    )
    problems = [
        {
            "registro_chave": record.key,
            "campo": field,
            "valor_lido": read or "",
            "valor_esperado": expected or "",
        }
        for record in book.records
        for field, read, expected in record.problems
    ]
    if problems:
        connection.execute(insert(Pendencia), problems)
    connection.execute(
        text(
            "INSERT INTO busca (titulo, texto, tipo, referencia, livro_codigo, categoria) "
            "VALUES (:titulo, :texto, :tipo, :referencia, :livro_codigo, :categoria)"
        ),
        list(_search_rows(book, sections)),
    )


def _dump(blocks: list) -> list[dict]:
    return [block.model_dump() for block in export_blocks(blocks)]


def _record_row(record: Record, book: Book, sections: dict[Section, int]) -> dict:
    content, blocks = record.content.model_dump(), _dump(record.blocks)
    serialized = json.dumps([record.name, content, blocks], ensure_ascii=False, sort_keys=True)
    checked = record.category in book.cross_checked and not record.problems
    return {
        "chave": record.key,
        "livro_codigo": book.code,
        "categoria": record.category,
        "nome": record.name,
        "nome_normalizado": normalize(record.name),
        "secao_id": sections.get(record.section),
        "pagina_impressa": record.page - book.page_offset,
        "pagina_pdf": record.page,
        "natureza": record.nature,
        "conteudo": content,
        "blocos": blocks,
        "impressao_digital": hashlib.sha256(serialized.encode()).hexdigest(),
        "status_validacao": "consistente" if checked else "extraido",
    }


def _search_rows(book: Book, sections: dict[Section, int]):
    covered = {id(section) for record in book.records for section in record.covers}
    for record in book.records:
        yield {
            "titulo": record.name,
            "texto": plain(to_text(export_blocks(record.blocks))),
            "tipo": "registro",
            "referencia": record.key,
            "livro_codigo": book.code,
            "categoria": record.category,
        }
    for section, number in sections.items():
        content = plain(to_text(export_blocks(section.blocks)))
        if id(section) in covered or not content:
            continue
        yield {
            "titulo": section.title,
            "texto": content,
            "tipo": "secao",
            "referencia": str(number),
            "livro_codigo": book.code,
            "categoria": "regra",
        }
