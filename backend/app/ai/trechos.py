"""Divide o texto dos livros em trechos curtos, cada um com a página em que está."""

import math
import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.conhecimento import Livro, Pagina, Registro, Secao
from app.services.busca import normalize

# Cabe com folga nos modelos de embeddings e deixa vários trechos no contexto de um PC modesto.
MAX_CHARS = 1100
# Uma seção que só apresenta as filhas, como "segue estas regras", leva junto o texto delas.
INTRODUCTION = 200
SENTENCE = re.compile(r"(?<=[.!?:;])\s+")
WORD = re.compile(r"\w{4,}")


@dataclass(frozen=True)
class Trecho:
    id: str
    livro: str
    livro_titulo: str
    pagina: int
    titulo: str
    caminho: str
    texto: str
    tipo: str
    referencia: str
    categoria: str


def read_passages(books: Session) -> Iterator[Trecho]:
    titles = {book.codigo: book.titulo for book in books.scalars(select(Livro))}
    pages = {
        (code, page): frozenset(WORD.findall(normalize(content)))
        for code, page, content in books.execute(
            select(Pagina.livro_codigo, Pagina.pagina_impressa, Pagina.texto)
        )
        if page is not None
    }
    sections = {
        row.id: row
        for row in books.execute(
            select(
                Secao.id, Secao.secao_mae_id, Secao.titulo,
                Secao.pagina_impressa, Secao.pagina_impressa_fim,
            )
        )
    }  # fmt: skip
    records = {
        row.chave: row
        for row in books.execute(
            select(
                Registro.chave, Registro.secao_id, Registro.pagina_impressa, Registro.conteudo
            )
        )
    }  # fmt: skip
    rows = books.execute(
        text("SELECT titulo, texto, tipo, referencia, livro_codigo, categoria FROM busca")
    ).all()
    children: dict[int, list[str]] = defaultdict(list)
    for row in rows:
        if row.tipo == "secao" and (parent := sections[int(row.referencia)].secao_mae_id):
            children[parent].append(f"{row.titulo}. {row.texto}")
    for row in rows:
        content = row.texto
        if row.tipo == "registro":
            record = records[row.referencia]
            section = sections.get(record.secao_id)
            first = record.pagina_impressa
            last = section.pagina_impressa_fim if section else first
            path = _path(sections, record.secao_id)
            path = path[:-1] if path and path[-1] == row.titulo else path
            content += _price(record.conteudo, content)
        else:
            section = sections[int(row.referencia)]
            first, last = section.pagina_impressa, section.pagina_impressa_fim
            path = _path(sections, section.secao_mae_id)
            if len(content) < INTRODUCTION:
                content = _with_children(content, children[section.id])
        page = first
        for number, chunk in enumerate(split(content)):
            page = _page_of(chunk, row.livro_codigo, page, last, pages)
            yield Trecho(
                id=f"{row.livro_codigo}:{row.tipo}:{row.referencia}:{number}",
                livro=row.livro_codigo,
                livro_titulo=titles[row.livro_codigo],
                pagina=page,
                titulo=row.titulo,
                caminho=" › ".join(path),
                texto=chunk,
                tipo=row.tipo,
                referencia=row.referencia,
                categoria=row.categoria,
            )


def _with_children(content: str, children: list[str]) -> str:
    for child in children:
        if len(content) + len(child) + 2 > MAX_CHARS:
            break
        content = f"{content}\n\n{child}"
    return content


def _price(fields: dict, content: str) -> str:
    """Preço e peso que o livro mostra em uma tabela, longe da descrição do item."""
    if not fields.get("custo") or fields["custo"] in content:
        return ""
    weight = f". Peso: {fields['peso']}" if fields.get("peso") else ""
    return f"\n\nCusto: {fields['custo']}{weight}."


def split(content: str, limit: int = MAX_CHARS) -> list[str]:
    """Junta parágrafos até o limite. Uma tabela cortada repete o título e o cabeçalho."""
    chunks: list[str] = []
    current = ""
    for paragraph in filter(None, (item.strip() for item in content.split("\n\n"))):
        if current and len(current) + len(paragraph) + 2 > limit:
            chunks.append(current)
            current = ""
        if len(paragraph) <= limit:
            current = f"{current}\n\n{paragraph}" if current else paragraph
            continue
        *full, current = _split_long(paragraph, limit)
        chunks += full
    return [*chunks, current] if current else chunks


def _split_long(paragraph: str, limit: int) -> list[str]:
    lines = paragraph.split("\n")
    table = next((index for index, line in enumerate(lines) if " | " in line), None)
    heading = "\n".join(lines[: table + 1]) if table is not None and table < 3 else ""
    if len(heading) > limit // 3:
        heading = ""
    pieces = [
        piece
        for line in lines
        for piece in ([line] if len(line) <= limit else SENTENCE.split(line))
    ]
    # Partes parecidas em tamanho, para não sobrar uma última com duas linhas.
    parts = math.ceil(len(paragraph) / (limit - len(heading)))
    target = min(limit, len(heading) + math.ceil(1.08 * len(paragraph) / parts))
    chunks, current = [], ""
    for piece in pieces:
        if current and len(current) + len(piece) + 1 > target:
            chunks.append(current)
            current = heading if " | " in piece else ""
        current = f"{current}\n{piece}" if current else piece
    return [*chunks, current]


def _path(sections: dict, section_id: int | None) -> list[str]:
    path: list[str] = []
    while section_id is not None:
        section = sections[section_id]
        path.insert(0, section.titulo)
        section_id = section.secao_mae_id
    return path


def _page_of(chunk: str, book: str, first: int, last: int, pages: dict) -> int:
    """Página com mais palavras do trecho. No empate, a primeira."""
    if first >= last:
        return first
    words = frozenset(WORD.findall(normalize(chunk)))
    return max(range(first, last + 1), key=lambda p: (len(words & pages.get((book, p), set())), -p))
