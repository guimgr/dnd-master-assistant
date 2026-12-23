"""Importa os PDFs dos livros: python -m ingestion [arquivo.pdf ...]"""

import argparse
import hashlib
import sys
import time
import traceback
from pathlib import Path

from app.core.config import get_settings
from ingestion.dmg import livro as dmg
from ingestion.gravacao import save
from ingestion.imagens import render_pages
from ingestion.leitura import is_reading, keep_reading
from ingestion.livro import Book, MissingReading, Source
from ingestion.mm import livro as mm
from ingestion.pdf import PdfBook
from ingestion.phb import livro as phb

READERS = [phb, dmg, mm]
MAX_WARNINGS = 8


def main() -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(prog="python -m ingestion", description=__doc__)
    parser.add_argument("arquivos", nargs="*", type=Path, help="PDFs e arquivo de correções")
    given = parser.parse_args().arquivos
    for path in filter(is_reading, given):
        if not path.is_file():
            print(f"Arquivo não encontrado: {path}")
            return 1
        keep_reading(path, settings.books_dir)
        print(f"Arquivo de correções guardado: {path.name}")
    files = [path for path in given if not is_reading(path)]
    if not files:
        settings.books_dir.mkdir(parents=True, exist_ok=True)
        # Com duas cópias do mesmo livro, fica a última: a maior, que tem as imagens melhores.
        files = sorted(
            settings.books_dir.glob("*.[pP][dD][fF]"), key=lambda path: path.stat().st_size
        )
    if not files:
        print(f"Nenhum PDF encontrado. Copie os livros para esta pasta:\n{settings.books_dir}")
        return 1
    missing = [path.name for path in files if not import_book(path)]
    if len(missing) == len(files):
        print("\nNenhum livro foi importado.")
        return 1
    if missing:
        print("\nImportação terminada, mas estes arquivos ficaram de fora:")
        for name in missing:
            print(f"  {name}")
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
            print(
                "  Livro não reconhecido. São aceitos o Livro do Jogador, o Livro do Mestre e o "
                "Livro dos Monstros."
            )
            return False
        print("  Lendo o texto...")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        book: Book = reader.read_source(Source(pdf, path, digest, settings.books_dir))
        print("  Gravando...")
        save(book, digest, settings.knowledge_path)
        print("  Gerando as imagens das páginas...")
        try:
            render_pages(path, len(pdf), settings.pages_dir / book.code)
        except Exception:  # O texto já está gravado, e as imagens são só para conferência.
            traceback.print_exc()
            print("  O texto entrou, mas faltam imagens das páginas. Repita a importação.")
    except MissingReading as error:
        print(f"  {error}")
        return False
    except Exception:  # Um livro com problema não impede os outros.
        traceback.print_exc()
        print(
            "  Este livro não foi importado. Mande uma foto desta tela para quem cuida do programa."
        )
        return False
    finally:
        pdf.close()
    report(book, time.monotonic() - started)
    return True


def report(book: Book, seconds: float) -> None:
    pending = sum(1 for record in book.records if record.problems)
    print(f"  {book.title}: {len(book.records)} registros em {seconds:.0f} s.")
    print(f"  {pending} registros têm divergências para você revisar no aplicativo.")
    for problem in book.problems[:MAX_WARNINGS]:
        print(f"  Aviso: {problem}")
    if len(book.problems) > MAX_WARNINGS:
        print(f"  E mais {len(book.problems) - MAX_WARNINGS} avisos.")
    if book.action:
        print(f"\n  ATENÇÃO: {book.action}")


if __name__ == "__main__":
    sys.exit(main())
