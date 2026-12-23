"""Lê os livros importados e entrega ao motor de regras, com as correções da pessoa aplicadas."""

import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import replace
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.knowledge import KnowledgeDatabase
from app.models import Correcao, Revisao
from app.models.conhecimento import Registro as Linha
from app.models.conhecimento import Secao
from app.rules_engine.base import Ref
from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.loja import CONSUMIVEIS, DEPARTAMENTOS, listar_ofertas
from app.schemas.item_magico import ItemMagicoLista
from app.schemas.personagem import EquipamentoLista, LojaLista, MagiaLista
from app.services.bestiario import MONSTER_BOOK
from app.services.biblioteca import apply_corrections

RULEBOOK = "phb"
DM_BOOK = "dmg"
CATEGORIES = (
    "antecedente", "classe", "condicao", "criatura", "equipamento", "especie", "magia",
    "opcao_classe", "subclasse", "talento",
)  # fmt: skip
DM_CATEGORIES = (
    "armadilha", "contagio", "criatura", "equipamento", "instalacao_bastiao", "item_magico",
    "perigo", "veneno",
)  # fmt: skip
WITH_TEXT = {"item_magico", "opcao_classe"}
SPELL_FIELDS = (
    "circulo", "escola", "classes", "tempo_conjuracao", "ritual", "alcance", "duracao",
    "concentracao",
)  # fmt: skip
EQUIPMENT_FIELDS = (
    "tipo", "custo", "custo_pc", "peso", "dano", "tipo_dano", "propriedades", "maestria",
    "classe_armadura", "forca_minima",
)  # fmt: skip
MAGIC_ITEM_FIELDS = (
    "categoria", "subtipo", "raridades", "raridade_texto", "sintonizacao",
    "sintonizacao_requisito",
)  # fmt: skip
CHARGES = re.compile(r"\bcargas?\b", re.I)
CURSE = re.compile(r"\*\*\*Maldição", re.I)
FEATURE_TITLE = re.compile(r"^Nível \d+: (.+)$")


class CatalogoLoader:
    """Guarda em memória os registros originais. O livro só muda quando é importado de novo."""

    def __init__(self, knowledge: KnowledgeDatabase) -> None:
        self._knowledge = knowledge
        self._stamp: float | None = None
        self._records: dict[str, Registro] = {}

    def load(self, session: Session) -> Catalogo:
        records = dict(self._originals())
        rejected = set(
            session.scalars(select(Revisao.registro_chave).where(Revisao.decisao == "rejeitado"))
        )
        corrections: dict[str, list[Correcao]] = defaultdict(list)
        for correction in session.scalars(select(Correcao)):
            corrections[correction.registro_chave].append(correction)
        for key in (rejected | corrections.keys()) & records.keys():
            data = apply_corrections(records[key].dados, corrections.get(key, []))
            records[key] = replace(records[key], dados=data, rejeitado=key in rejected)
        return Catalogo(records.values())

    def _originals(self) -> dict[str, Registro]:
        if not self._knowledge.available:
            return {}
        stamp = self._knowledge.path.stat().st_mtime
        if stamp != self._stamp:
            with self._knowledge.session() as books:
                self._records = {item.chave: item for item in _read(books)}
            self._stamp = stamp
        return self._records


def list_spells(catalogo: Catalogo) -> list[MagiaLista]:
    return [
        MagiaLista(
            chave=item.chave,
            nome=item.nome,
            pagina=item.ref.pagina,
            componentes=", ".join(
                letter
                for letter, field in (("V", "verbal"), ("S", "somatico"), ("M", "material"))
                if item.dados[field]
            ),
            rejeitado=item.rejeitado,
            **{field: item.dados[field] for field in SPELL_FIELDS},
        )
        for item in catalogo.listar("magia")
    ]


def list_equipment(catalogo: Catalogo) -> list[EquipamentoLista]:
    return [
        EquipamentoLista(
            chave=item.chave,
            nome=item.nome,
            pagina=item.ref.pagina,
            rejeitado=item.rejeitado,
            desvantagem_furtividade=bool(item.dados["desvantagem_furtividade"]),
            **{field: item.dados[field] for field in EQUIPMENT_FIELDS},
        )
        for item in catalogo.listar("equipamento")
    ]


def list_magic_items(catalogo: Catalogo) -> list[ItemMagicoLista]:
    return [
        ItemMagicoLista(
            chave=item.chave,
            nome=item.nome,
            pagina=item.ref.pagina,
            cargas=bool(CHARGES.search(item.texto)),
            # O livro abre a descrição da maldição com "Maldição." em destaque.
            amaldicoado=bool(CURSE.search(item.texto)),
            consumivel=item.dados["categoria"] in ("Poção", "Pergaminho")
            or item.chave in CONSUMIVEIS,
            rejeitado=item.rejeitado,
            **{field: item.dados[field] for field in MAGIC_ITEM_FIELDS},
        )
        for item in catalogo.listar("item_magico")
    ]


def list_shop(catalogo: Catalogo) -> LojaLista:
    return LojaLista(departamentos=list(DEPARTAMENTOS), ofertas=listar_ofertas(catalogo))


def _read(books: Session) -> Iterator[Registro]:
    pages = _feature_pages(books)
    rows = books.scalars(
        select(Linha).where(
            or_(
                and_(Linha.livro_codigo == RULEBOOK, Linha.categoria.in_(CATEGORIES)),
                and_(Linha.livro_codigo == DM_BOOK, Linha.categoria.in_(DM_CATEGORIES)),
                and_(Linha.livro_codigo == MONSTER_BOOK, Linha.categoria == "criatura"),
            )
        )
    )
    for row in rows:
        yield Registro(
            chave=row.chave,
            nome=row.nome,
            categoria=row.categoria,
            ref=Ref(row.livro_codigo, row.pagina_impressa),
            dados=row.conteudo,
            tabelas={item["titulo"]: item["linhas"] for item in _tables(row.blocos)},
            texto=_plain_text(row.blocos) if row.categoria in WITH_TEXT else "",
            paginas=pages.get(row.secao_id or 0, {}),
        )


def _tables(blocks: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    for block in blocks:
        if block["tipo"] == "tabela":
            yield block
        elif block["tipo"] == "quadro":
            yield from _tables(block["blocos"])


def _plain_text(blocks: list[dict[str, Any]]) -> str:
    return "\n\n".join(item["texto"] for item in blocks if "texto" in item)


def _feature_pages(books: Session) -> dict[int, dict[str, int]]:
    """Página de cada "Nível N: Nome", agrupada por todas as seções que a contêm."""
    rows = books.execute(
        select(Secao.id, Secao.secao_mae_id, Secao.titulo, Secao.pagina_impressa).where(
            Secao.livro_codigo == RULEBOOK
        )
    ).all()
    parents = {row.id: row.secao_mae_id for row in rows}
    pages: dict[int, dict[str, int]] = defaultdict(dict)
    for row in rows:
        title = FEATURE_TITLE.match(row.titulo)
        parent = row.secao_mae_id
        while title and parent:
            pages[parent].setdefault(title[1], row.pagina_impressa)
            parent = parents.get(parent)
    return pages
