"""Imagens das páginas, para conferir o texto com o livro."""

from pathlib import Path

from ingestion.paralelo import map_pages
from ingestion.pdf import PdfBook


def render_pages(path: Path, total: int, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    map_pages(_render, path, total, target)


def _render(path: Path, numbers: range, target: Path) -> None:
    pdf = PdfBook(path)
    try:
        for number in numbers:
            pdf.render(number, target / f"{number:03d}.jpg")
    finally:
        pdf.close()
