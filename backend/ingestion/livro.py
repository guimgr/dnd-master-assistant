"""Resultado da leitura de um livro, igual para todos os livros."""

from dataclasses import dataclass
from pathlib import Path

from ingestion.estrutura import Section
from ingestion.pdf import PdfBook
from ingestion.registro import Record


@dataclass
class Source:
    """O PDF aberto e o que cada leitor pode precisar além dele."""

    pdf: PdfBook
    path: Path
    sha256: str
    readings_dir: Path


class MissingReading(Exception):
    """Falta o arquivo com o texto do livro. A mensagem diz à pessoa o que fazer."""


@dataclass
class ImportedPage:
    number: int
    printed: int | None
    method: str
    text: str


@dataclass
class Book:
    code: str
    title: str
    edition: str
    translation: str
    page_offset: int
    root: Section
    records: list[Record]
    pages: list[ImportedPage]
    # Categorias comparadas com outra parte do livro ou com contas que precisam fechar.
    cross_checked: set[str]
    problems: list[str]
    # O que a pessoa pode fazer para importar melhor.
    action: str = ""
