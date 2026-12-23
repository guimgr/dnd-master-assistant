"""Roda `python -m ingestion` do começo ao fim com livros falsos: testar_importacao.py PASTA

Os PDFs têm o número de páginas dos verdadeiros e quase nada dentro. A interpretação do conteúdo
é trocada por um livro vazio; abrir, ler, gravar e gerar as imagens são os de verdade.
Serve para o pacote do Windows, onde os livros não podem estar.
"""

import os
import runpy
import sqlite3
import sys
from pathlib import Path

folder = Path(sys.argv[1])
os.environ["DND_DATA_DIR"] = str(folder)
sys.path.insert(0, str(Path.cwd()))

import pymupdf  # noqa: E402

from app.schemas.registros import Modelo  # noqa: E402
from ingestion.dmg import livro as dmg  # noqa: E402
from ingestion.estrutura import Section  # noqa: E402
from ingestion.livro import Book, ImportedPage  # noqa: E402
from ingestion.phb import livro as phb  # noqa: E402
from ingestion.registro import Record  # noqa: E402

PHB = ("Livro do Jogador.pdf", phb.PAGE_COUNT, phb.FIRST_PAGE, "Bem-vindo à Aventura")
DMG = ("Livro do Mestre.pdf", dmg.PAGE_COUNT, 8, "escudo do DM")


def create(name: str, total: int, marked: int, text: str) -> None:
    with pymupdf.open() as document:
        for number in range(1, total + 1):
            page = document.new_page(width=200, height=200)
            if number == marked:
                page.insert_text((10, 50), text)
        document.save(folder / "livros" / name)


def reader(module, code: str):
    """Um registro e uma seção bastam para gravar. As páginas são as que o PDF trouxe."""

    def read(pages, reading=None) -> Book:
        if len(pages) != module.PAGE_COUNT:
            raise SystemExit(f"{code}: {len(pages)} páginas lidas de {module.PAGE_COUNT}")
        root = Section("Livro", 0, 1, len(pages))
        section = Section("Capítulo de teste", 1, 10, 10, root)
        root.children.append(section)
        record = Record(code, "termo", "Termo de teste", 10, Modelo(), section)
        return Book(
            code, module.TITLE, "2024", "teste", module.PAGE_OFFSET, root, [record],
            [ImportedPage(page.number, None, "teste", "") for page in pages], set(), [],
        )  # fmt: skip

    return read


def main() -> None:
    (folder / "livros").mkdir(parents=True, exist_ok=True)
    create(*PHB)
    create(*DMG)
    phb.read, dmg.read = reader(phb, "phb"), reader(dmg, "dmg")
    sys.argv = ["ingestion"]
    try:
        runpy.run_module("ingestion", run_name="__main__", alter_sys=True)
    except SystemExit as end:
        if end.code:
            raise SystemExit("A importação falhou.") from end
    with sqlite3.connect(folder / "database" / "conhecimento.db") as database:
        saved = [code for (code,) in database.execute("SELECT codigo FROM livro ORDER BY codigo")]
    images = {
        code: len(list((folder / "paginas" / code).glob("*.jpg"))) for code in ("phb", "dmg")
    }
    if saved != ["dmg", "phb"] or images != {"phb": phb.PAGE_COUNT, "dmg": dmg.PAGE_COUNT}:
        raise SystemExit(f"Faltou parte: livros {saved}, imagens {images}")
    print("Importação completa.")


if __name__ == "__main__":
    main()
