"""Importação do Livro dos Monstros, da transcrição aos registros."""

from ingestion.conferencia import apply_decisions
from ingestion.estrutura import build_tree
from ingestion.livro import Book, ImportedPage, MissingReading, Source
from ingestion.mm.conferencias import DECISIONS
from ingestion.mm.registros import extract
from ingestion.mm.transcricao import Transcription, load_transcription
from ingestion.mm.validacao import CROSS_CHECKED, validate
from ingestion.pdf import PdfBook

CODE = "mm"
TITLE = "Livro dos Monstros"
PAGE_COUNT = 391
PAGE_OFFSET = 3
LAST_PRINTED = 384


def recognizes(pdf: PdfBook) -> bool:
    """O PDF é só fotografia: tem o número certo de páginas e nenhum texto."""
    return len(pdf) == PAGE_COUNT and not any(pdf.page(number).lines for number in (8, 100, 300))


def read_source(source: Source) -> Book:
    transcription = load_transcription(source.readings_dir, CODE, source.sha256)
    if transcription is None:
        raise MissingReading(
            f"Este PDF é só fotografia, e o texto dele vem no arquivo {CODE}.json.gz. Copie esse "
            "arquivo para a pasta dos livros, ou arraste-o para cima de importar_livros.bat, e "
            f"importe de novo. Pasta dos livros: {source.readings_dir}"
        )
    book = read(transcription)
    if not transcription.same_pdf:
        book.action = (
            "o texto foi preparado com outra cópia deste livro. Compare algumas fichas com a "
            "imagem da página. Se as páginas não baterem, avise quem cuida do programa."
        )
    return book


def read(transcription: Transcription) -> Book:
    blocks, stat_blocks = transcription.read()
    root = build_tree(blocks)
    records = extract(root, stat_blocks)
    problems = validate(root, records, transcription.index)
    problems += apply_decisions(records, DECISIONS)
    texts = transcription.page_texts()
    return Book(
        code=CODE,
        title=TITLE,
        edition="2025",
        translation="oficial",
        page_offset=PAGE_OFFSET,
        root=root,
        records=records,
        pages=[
            ImportedPage(
                number,
                _printed(number),
                "texto digitalizado e conferido",
                texts.get(number, ""),
            )
            for number in range(1, PAGE_COUNT + 1)
        ],
        cross_checked=CROSS_CHECKED,
        problems=problems,
    )


def _printed(number: int) -> int | None:
    printed = number - PAGE_OFFSET
    return printed if 1 <= printed <= LAST_PRINTED else None
