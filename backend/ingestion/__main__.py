"""Importa os PDFs dos livros: python -m ingestion [arquivo.pdf ...]"""

import argparse
import hashlib
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from app.core.config import get_settings
from ingestion.dmg import livro as dmg
from ingestion.gravacao import save
from ingestion.livro import Book, Source
from ingestion.pdf import PdfBook
from ingestion.phb import livro as phb

READERS = [phb, dmg]


def main() -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(prog="python -m ingestion", description=__doc__)
    parser.add_argument("arquivos", nargs="*", type=Path, help="PDFs dos livros")
    files = parser.parse_args().arquivos
    if not files:
        settings.books_dir.mkdir(parents=True, exist_ok=True)
        files = sorted(settings.books_dir.glob("*.[pP][dD][fF]"))
    if not files:
        print(f"Nenhum PDF encontrado. Copie os livros para esta pasta:\n{settings.books_dir}")
        return 1
    imported = sum(import_book(path) for path in files)
    if not imported:
        print("\nNenhum livro foi importado.")
        return 1
    print("\nPronto. Abra o aplicativo e entre em Biblioteca de regras.")
    return 0


def import_book(path: Path) -> bool:
    settings = get_settings()
    print(f"\n{path.name}")
    if not path.is_file():
        print("  Arquivo não encontrado.")
        return False
    started = time.monotonic()
    try:
        pdf = PdfBook(path)
    except Exception as error:  # O PyMuPDF não tem uma classe única de erro.
        print(f"  Não foi possível abrir o PDF: {error}")
        return False
    try:
        reader = next((item for item in READERS if item.recognizes(pdf)), None)
        if reader is None:
            print("  Livro não reconhecido. São aceitos o Livro do Jogador e o Livro do Mestre.")
            return False
        print("  Lendo o texto...")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        book: Book = reader.read_source(Source(pdf, path, digest, settings.books_dir))
        print("  Gravando...")
        save(book, digest, settings.knowledge_path)
        print("  Gerando as imagens das páginas...")
        render_pages(path, len(pdf), settings.pages_dir / book.code)
    finally:
        pdf.close()
    report(book, time.monotonic() - started)
    return True


def render_pages(path: Path, total: int, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    # O Windows aceita no máximo 61 processos.
    workers = min(max(1, (os.cpu_count() or 2) - 1), 16)
    numbers = [range(start, total + 1, workers) for start in range(1, workers + 1)]
    with ProcessPoolExecutor(workers) as pool:
        # list() espera todos e repassa qualquer erro.
        list(pool.map(_render, [path] * workers, numbers, [target] * workers))


def _render(path: Path, numbers: range, target: Path) -> None:
    pdf = PdfBook(path)
    try:
        for number in numbers:
            pdf.render(number, target / f"{number:03d}.jpg")
    finally:
        pdf.close()


def report(book: Book, seconds: float) -> None:
    pending = sum(1 for record in book.records if record.problems)
    print(f"  {book.title}: {len(book.records)} registros em {seconds:.0f} s.")
    print(f"  {pending} registros têm divergências para você revisar no aplicativo.")
    for problem in book.problems:
        print(f"  Aviso: {problem}")


if __name__ == "__main__":
    sys.exit(main())
