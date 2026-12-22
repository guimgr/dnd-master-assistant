"""Resultado da leitura de um livro, igual para todos os livros."""

from dataclasses import dataclass

from ingestion.estrutura import Section
from ingestion.registro import Record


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
