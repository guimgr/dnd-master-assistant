import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.errors import AppError, NotFoundError
from app.core.knowledge import KnowledgeDatabase
from app.models import Correcao, Historico, Revisao
from app.models.conhecimento import Livro, Pendencia, Registro, Secao
from app.schemas.biblioteca import (
    Biblioteca,
    CampoEditavel,
    CorrecaoGravar,
    CorrecaoLida,
    ItemSumario,
    LivroImportado,
    PaginaBusca,
    PaginaRegistros,
    PendenciaLida,
    Referencia,
    RegistroDetalhe,
    RegistroResumo,
    ResultadoBusca,
    RevisaoGravar,
    SecaoDetalhe,
    TrechoBusca,
    Valor,
)
from app.schemas.registros import CONTENT_MODELS
from app.services.bestiario import MONSTER_BOOK
from app.services.busca import match_expression, normalize

MARK_START, MARK_END = "\x02", "\x03"
# "Nível 1: Fúria" conta como título "Fúria".
LEVEL_PREFIX = re.compile(r"^Nível \d+: ")
# O título pesa mais que o texto. Um título igual à busca vem sempre primeiro.
MATCHES = """
FROM busca
WHERE busca MATCH :expression
  AND (:livro IS NULL OR livro_codigo = :livro)
  AND (:categoria IS NULL OR categoria = :categoria)
"""
SEARCH = f"""
SELECT tipo, referencia, titulo, categoria,
       snippet(busca, 1, :start, :end, '…', 28) AS trecho
{MATCHES}
ORDER BY {{exact}} DESC, bm25(busca, 12.0, 1.0), rowid
LIMIT :limit OFFSET :offset
"""


class BibliotecaService:
    """Lê os livros e aplica por cima as revisões e correções da pessoa."""

    def __init__(
        self, session: Session, knowledge: KnowledgeDatabase, books_dir: Path, pages_dir: Path
    ) -> None:
        self._session = session
        self._knowledge = knowledge
        self._books_dir = books_dir
        self._pages_dir = pages_dir

    # Consulta

    def overview(self) -> Biblioteca:
        if not self._knowledge.available:
            return Biblioteca(livros=[], pasta_livros=str(self._books_dir), divergencias=0)
        with self._knowledge.session() as books:
            imported = [
                LivroImportado(
                    codigo=book.codigo,
                    titulo=book.titulo,
                    edicao=book.edicao,
                    origem_traducao=book.origem_traducao,
                    importado_em=book.importado_em,
                    registros=book.relatorio["registros"],
                    problemas=book.relatorio["problemas"],
                    acao=book.relatorio.get("acao", ""),
                )
                for book in books.scalars(select(Livro).order_by(Livro.titulo))
            ]
            pending = [item for item in self._summaries(books) if _needs_review(item)]
        return Biblioteca(
            livros=imported, pasta_livros=str(self._books_dir), divergencias=len(pending)
        )

    def search(
        self, query: str, livro: str | None, categoria: str | None, limit: int, offset: int
    ) -> PaginaBusca:
        with self._knowledge.session() as books:
            for every_word in (True, False):
                expression = match_expression(query, every_word=every_word)
                if expression is None:
                    break
                filters = {"expression": expression, "livro": livro, "categoria": categoria}
                total = books.scalar(text(f"SELECT count(*) {MATCHES}"), filters)
                if not total:
                    continue
                # A comparação sem acentos é feita aqui, porque o SQLite não tem essa função.
                titles = self._exact_titles(books, query, expression)
                names = {f"exact{index}": title for index, title in enumerate(titles)}
                marks = ", ".join(f":{name}" for name in names)
                exact = f"titulo IN ({marks})" if names else "NULL"
                paging = {"start": MARK_START, "end": MARK_END, "limit": limit, "offset": offset}
                rows = books.execute(
                    text(SEARCH.format(exact=exact)), {**filters, **names, **paging}
                ).all()
                return PaginaBusca(
                    total=total,
                    aproximada=not every_word,
                    resultados=self._results(books, rows),
                )
        return PaginaBusca(total=0, aproximada=False, resultados=[])

    def records(
        self,
        livro: str | None,
        categoria: str | None,
        apenas_divergentes: bool,
        limit: int,
        offset: int,
    ) -> PaginaRegistros:
        with self._knowledge.session() as books:
            items = [
                item
                for item in self._summaries(books, livro, categoria)
                if not apenas_divergentes or _needs_review(item)
            ]
        return PaginaRegistros(total=len(items), registros=items[offset : offset + limit])

    def record(self, chave: str) -> RegistroDetalhe:
        with self._knowledge.session() as books:
            record = self._get_record(books, chave)
            problems = books.scalars(select(Pendencia).where(Pendencia.registro_chave == chave))
            pendencias = [
                PendenciaLida(
                    campo=item.campo,
                    valor_lido=item.valor_lido,
                    valor_esperado=item.valor_esperado,
                )
                for item in problems
            ]
            path = self._record_path(books, record)
            group = self._monster_group(books, record)
            book = books.get_one(Livro, record.livro_codigo)

        review = self._review(chave)
        corrections = self._corrections(chave)
        content = apply_corrections(record.conteudo, corrections)
        return RegistroDetalhe(
            chave=record.chave,
            nome=record.nome,
            categoria=record.categoria,
            referencia=_reference(book, record.pagina_impressa),
            situacao=_situation(record.status_validacao, record.impressao_digital, review),
            divergencias=len(pendencias),
            caminho=path,
            secao_id=record.secao_id,
            grupo=group,
            natureza=record.natureza,
            conteudo=content,
            blocos=record.blocos,
            pendencias=pendencias,
            correcoes=[
                CorrecaoLida(
                    campo=item.campo,
                    valor_original=item.valor_original,
                    valor_corrigido=item.valor_corrigido,
                    motivo=item.motivo,
                    atual=_is_current(record.conteudo, item),
                )
                for item in corrections
            ],
            campos=[CampoEditavel(campo=k, valor=v) for k, v in editable_fields(content)],
            observacao=review.observacao if review else "",
            revisao_desatualizada=bool(
                review and review.impressao_digital != record.impressao_digital
            ),
        )

    def contents(self, livro: str) -> list[ItemSumario]:
        with self._knowledge.session() as books:
            self._get_book(books, livro)
            sections = books.scalars(
                select(Secao).where(Secao.livro_codigo == livro).order_by(Secao.ordem)
            )
            return [_contents_item(section) for section in sections]

    def section(self, secao_id: int) -> SecaoDetalhe:
        with self._knowledge.session() as books:
            section = books.get(Secao, secao_id)
            if section is None:
                raise NotFoundError("Seção não encontrada.")
            children = books.scalars(
                select(Secao).where(Secao.secao_mae_id == secao_id).order_by(Secao.ordem)
            )
            return SecaoDetalhe(
                id=section.id,
                titulo=section.titulo,
                caminho=self._path(books, section.secao_mae_id),
                referencia=_reference(
                    books.get_one(Livro, section.livro_codigo), section.pagina_impressa
                ),
                pagina_fim=section.pagina_impressa_fim,
                blocos=section.blocos,
                filhas=[_contents_item(child) for child in children],
            )

    def page_image(self, livro: str, pagina: int) -> Path:
        with self._knowledge.session() as books:
            book = self._get_book(books, livro)
        path = self._pages_dir / book.codigo / f"{pagina + book.deslocamento_pagina:03d}.jpg"
        if not path.is_file():
            raise NotFoundError("Imagem da página não encontrada. Importe o livro de novo.")
        return path

    # Revisão

    def save_review(self, chave: str, data: RevisaoGravar) -> RegistroDetalhe:
        with self._knowledge.session() as books:
            fingerprint = self._get_record(books, chave).impressao_digital
        review = self._review(chave)
        before = _review_values(review)
        if review is None:
            review = Revisao(registro_chave=chave)
            self._session.add(review)
        review.impressao_digital = fingerprint
        review.decisao = data.decisao
        review.observacao = data.observacao
        self._session.flush()
        self._log("revisao", review.id, "revisar", before, _review_values(review))
        return self.record(chave)

    def remove_review(self, chave: str) -> RegistroDetalhe:
        review = self._review(chave)
        if review is not None:
            self._log("revisao", review.id, "remover", _review_values(review), {})
            self._session.delete(review)
            self._session.flush()
        return self.record(chave)

    def save_correction(self, chave: str, data: CorrecaoGravar) -> RegistroDetalhe:
        with self._knowledge.session() as books:
            record = self._get_record(books, chave)
        if data.campo not in dict(editable_fields(record.conteudo)):
            raise AppError("Este campo não pode ser corrigido.")
        original = _get(record.conteudo, data.campo)
        corrections = self._corrections(chave)
        correction = next((item for item in corrections if item.campo == data.campo), None)
        before = _correction_values(correction)
        if correction is None:
            correction = Correcao(registro_chave=chave, campo=data.campo)
            corrections.append(correction)
        correction.valor_original = original
        correction.valor_corrigido = data.valor
        correction.motivo = data.motivo
        try:
            CONTENT_MODELS[record.categoria].model_validate(
                apply_corrections(record.conteudo, corrections), strict=True
            )
        except ValidationError as error:
            self._session.rollback()
            raise AppError("Este valor não é aceito neste campo.") from error
        self._session.add(correction)
        self._session.flush()
        self._log("correcao", correction.id, "corrigir", before, _correction_values(correction))
        # A conferência anterior não viu este valor.
        self._discard_review(chave)
        return self.record(chave)

    def remove_correction(self, chave: str, campo: str) -> RegistroDetalhe:
        correction = next((c for c in self._corrections(chave) if c.campo == campo), None)
        if correction is None:
            raise NotFoundError("Correção não encontrada.")
        self._log("correcao", correction.id, "remover", _correction_values(correction), {})
        self._session.delete(correction)
        self._discard_review(chave)
        return self.record(chave)

    # Apoio

    def _discard_review(self, chave: str) -> None:
        review = self._review(chave)
        if review is not None:
            self._log("revisao", review.id, "remover", _review_values(review), {})
            self._session.delete(review)
        self._session.flush()

    def _log(self, entity: str, entity_id: str, action: str, before: dict, after: dict) -> None:
        self._session.add(
            Historico(
                entidade=entity, entidade_id=entity_id, acao=action, antes=before, depois=after
            )
        )

    def _review(self, chave: str) -> Revisao | None:
        return self._session.scalar(select(Revisao).where(Revisao.registro_chave == chave))

    def _corrections(self, chave: str) -> list[Correcao]:
        query = select(Correcao).where(Correcao.registro_chave == chave).order_by(Correcao.campo)
        return [*self._session.scalars(query)]

    @staticmethod
    def _get_book(books: Session, codigo: str) -> Livro:
        book = books.get(Livro, codigo)
        if book is None:
            raise NotFoundError("Livro não importado.")
        return book

    @staticmethod
    def _get_record(books: Session, chave: str) -> Registro:
        record = books.get(Registro, chave)
        if record is None:
            raise NotFoundError("Registro não encontrado.")
        return record

    def _summaries(
        self, books: Session, livro: str | None = None, categoria: str | None = None
    ) -> list[RegistroResumo]:
        problems = dict(
            books.execute(
                select(Pendencia.registro_chave, func.count()).group_by(Pendencia.registro_chave)
            ).all()
        )
        reviews = {item.registro_chave: item for item in self._session.scalars(select(Revisao))}
        titles = {book.codigo: book for book in books.scalars(select(Livro))}
        query = select(
            Registro.chave, Registro.nome, Registro.categoria, Registro.livro_codigo,
            Registro.pagina_impressa, Registro.status_validacao, Registro.impressao_digital,
        ).order_by(Registro.nome_normalizado)  # fmt: skip
        if livro:
            query = query.where(Registro.livro_codigo == livro)
        if categoria:
            query = query.where(Registro.categoria == categoria)
        return [
            RegistroResumo(
                chave=row.chave,
                nome=row.nome,
                categoria=row.categoria,
                referencia=_reference(titles[row.livro_codigo], row.pagina_impressa),
                situacao=_situation(
                    row.status_validacao, row.impressao_digital, reviews.get(row.chave)
                ),
                divergencias=problems.get(row.chave, 0),
            )
            for row in books.execute(query)
        ]

    @staticmethod
    def _exact_titles(books: Session, query: str, expression: str) -> list[str]:
        titles = books.scalars(
            text("SELECT DISTINCT titulo FROM busca WHERE busca MATCH :expression"),
            {"expression": f"titulo : ({expression})"},
        )
        return [
            title for title in titles if normalize(LEVEL_PREFIX.sub("", title)) == normalize(query)
        ]

    def _results(self, books: Session, rows: list[Any]) -> list[ResultadoBusca]:
        titles = {book.codigo: book for book in books.scalars(select(Livro))}
        results = []
        for row in rows:
            if row.tipo == "registro":
                record = books.get_one(Registro, row.referencia)
                book, page = record.livro_codigo, record.pagina_impressa
                path = self._record_path(books, record)
                situation = _situation(
                    record.status_validacao, record.impressao_digital, self._review(record.chave)
                )
            else:
                section = books.get_one(Secao, int(row.referencia))
                book, page = section.livro_codigo, section.pagina_impressa
                path, situation = self._path(books, section.secao_mae_id), None
            results.append(
                ResultadoBusca(
                    tipo=row.tipo,
                    referencia_id=row.referencia,
                    titulo=row.titulo,
                    categoria=row.categoria,
                    caminho=path,
                    referencia=_reference(titles[book], page),
                    situacao=situation,
                    trecho=_highlights(row.trecho),
                )
            )
        return results

    def _record_path(self, books: Session, record: Registro) -> list[str]:
        path = self._path(books, record.secao_id)
        # A última seção costuma ser o próprio registro.
        return path[:-1] if path and path[-1] == record.nome else path

    @staticmethod
    def _monster_group(books: Session, record: Registro) -> ItemSumario | None:
        """O texto sobre a criatura fica na seção do nome dela ou na do grupo, como Zumbis."""
        if record.categoria != "criatura" or record.livro_codigo != MONSTER_BOOK:
            return None
        section = books.get(Secao, record.secao_id)
        while section is not None and section.nivel > 2:
            section = books.get(Secao, section.secao_mae_id)
        return _contents_item(section) if section is not None and section.nivel == 2 else None

    @staticmethod
    def _path(books: Session, secao_id: int | None) -> list[str]:
        path: list[str] = []
        while secao_id is not None:
            section = books.get_one(Secao, secao_id)
            path.insert(0, section.titulo)
            secao_id = section.secao_mae_id
        return path


def _needs_review(item: RegistroResumo) -> bool:
    return item.divergencias > 0 and item.situacao not in ("validado", "rejeitado")


def _reference(book: Livro, page: int) -> Referencia:
    return Referencia(livro=book.codigo, livro_titulo=book.titulo, pagina=page)


def _situation(status: str, fingerprint: str, review: Revisao | None) -> str:
    if review is not None and review.impressao_digital == fingerprint:
        return review.decisao
    return status


def _contents_item(section: Secao) -> ItemSumario:
    return ItemSumario(
        id=section.id,
        secao_mae_id=section.secao_mae_id,
        titulo=section.titulo,
        nivel=section.nivel,
        pagina=section.pagina_impressa,
    )


def _highlights(snippet: str) -> list[TrechoBusca]:
    parts = re.split(f"{MARK_START}(.*?){MARK_END}", snippet, flags=re.S)
    return [
        TrechoBusca(texto=part, destaque=index % 2 == 1) for index, part in enumerate(parts) if part
    ]


def _review_values(review: Revisao | None) -> dict[str, Any]:
    if review is None:
        return {}
    return {
        "registro": review.registro_chave,
        "decisao": review.decisao,
        "observacao": review.observacao,
    }


def _correction_values(correction: Correcao | None) -> dict[str, Any]:
    if correction is None:
        return {}
    return {
        "registro": correction.registro_chave,
        "campo": correction.campo,
        "valor_original": correction.valor_original,
        "valor_corrigido": correction.valor_corrigido,
        "motivo": correction.motivo,
    }


# Correções. O campo é um caminho separado por "/", como "atributos/Força/valor".


def editable_fields(content: Any, prefix: str = "") -> Iterator[tuple[str, Valor]]:
    """Valores simples do conteúdo. Textos longos continuam como no livro."""
    items = content.items() if isinstance(content, dict) else enumerate(content)
    for key, value in items:
        path = f"{prefix}{key}"
        if isinstance(value, dict | list):
            yield from editable_fields(value, f"{path}/")
        elif not (isinstance(value, str) and len(value) > 300):
            yield path, value


def apply_corrections(content: dict[str, Any], corrections: list[Correcao]) -> dict[str, Any]:
    for correction in corrections:
        if _is_current(content, correction):
            content = _replaced(content, correction.campo.split("/"), correction.valor_corrigido)
    return content


def _is_current(content: dict[str, Any], correction: Correcao) -> bool:
    try:
        return _get(content, correction.campo) == correction.valor_original
    except (KeyError, IndexError, ValueError, TypeError):
        return False


def _get(content: Any, path: str) -> Any:
    for key in path.split("/"):
        content = content[int(key)] if isinstance(content, list) else content[key]
    return content


def _replaced(content: Any, path: list[str], value: Any) -> Any:
    """Cópia do conteúdo com um valor trocado. O original não muda."""
    if not path:
        return value
    if isinstance(content, list):
        index = int(path[0])
        changed = _replaced(content[index], path[1:], value)
        return [*content[:index], changed, *content[index + 1 :]]
    return {**content, path[0]: _replaced(content[path[0]], path[1:], value)}
