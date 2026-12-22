"""Livro inventado para os testes. Nenhum texto daqui vem dos livros oficiais."""

from app.schemas.registros import Glossario, Magia
from ingestion.estrutura import build_tree
from ingestion.layout import Heading, Paragraph, Table
from ingestion.livro import Book, ImportedPage
from ingestion.registro import Record

OFFSET = 6
SPELL = "phb:magia:chuva-de-queijo"
CONDITION = "phb:condicao:sonolento"


def build_book(code: str = "phb", spell_range: str = "10 metros", school: str = "Ilusão") -> Book:
    root = build_tree(
        [
            Heading(1, "Magias", 10, 0, 30),
            Paragraph("Toda magia de teste cheira a queijo.", 10),
            Heading(2, "Chuva de Queijo", 11, 0, 18),
            Paragraph("**Alcance:** " + spell_range, 11),
            Paragraph("Pedaços de queijo caem e causam 2d6 de dano.", 11),
            Heading(1, "Condições", 12, 0, 30),
            Heading(2, "Sonolento", 12, 0, 18),
            Paragraph("A criatura boceja <b>muito</b>.", 12),
            Heading(1, "Cozinha", 13, 0, 30),
            Paragraph("Assar pães exige um teste de Sabedoria.", 13),
            Table("Tempo de Forno", ["Pão", "Minutos"], [["Broa", "40"]], 13),
        ]
    )
    spell_section, condition_section = root.find("Chuva de Queijo"), root.find("Sonolento")
    spell = Record(
        book=code,
        category="magia",
        name="Chuva de Queijo",
        page=11,
        content=Magia(
            circulo=2,
            escola=school,
            classes=["Mago"],
            tempo_conjuracao="Ação",
            ritual=False,
            alcance=spell_range,
            verbal=True,
            somatico=False,
            material=None,
            material_custo_pc=None,
            material_consumido=False,
            duracao="Instantânea",
            concentracao=False,
        ),
        section=spell_section,
        covers=[spell_section],
        blocks=spell_section.blocks,
        problems=[("escola", school, "Evocação (lista)")],
    )
    condition = Record(
        book=code,
        category="condicao",
        name="Sonolento",
        page=12,
        content=Glossario(marcador="Condição"),
        section=condition_section,
        covers=[condition_section],
        blocks=condition_section.blocks,
    )
    return Book(
        code=code,
        title="Livro Fictício",
        edition="2024",
        translation="de teste",
        page_offset=OFFSET,
        root=root,
        records=[spell, condition],
        pages=[ImportedPage(n, n - OFFSET, "texto nativo", f"página {n}") for n in range(10, 14)],
        cross_checked={"magia"},
        problems=[],
    )
