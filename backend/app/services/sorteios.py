import random
import re
from collections.abc import Iterator
from typing import Any

from sqlalchemy import select

from app.core.errors import ConflictError, NotFoundError
from app.core.knowledge import KnowledgeDatabase
from app.models.conhecimento import Pagina, Secao
from app.rules_engine import improviso, tesouro
from app.rules_engine.base import Ref, normalizar
from app.rules_engine.catalogo import Catalogo
from app.rules_engine.ordens import ItemMagico
from app.rules_engine.sorteio import INFINITO, Entrada, Tabela, montar
from app.schemas.sorteio import (
    CampoPnj,
    CdTipica,
    FaixaDano,
    GerarPnj,
    GerarTesouro,
    Improviso,
    ItemSorteado,
    LinhaTabela,
    PnjGerado,
    ResultadoSorteio,
    Sortear,
    Sorteio,
    SugestaoPnj,
    TabelaDetalhe,
    TabelaResumo,
    Tesouro,
)

ALINHAMENTOS = (
    "Ordeiro e Bom", "Neutro e Bom", "Caótico e Bom", "Ordeiro e Neutro", "Neutro",
    "Caótico e Neutro", "Ordeiro e Mau", "Neutro e Mau", "Caótico e Mau",
)  # fmt: skip
NOMES = re.compile(r"^\d: Nomes ")
PREPOSITION = re.compile(r"^d[eao]s?$")
ITEM_VARIANT = re.compile(r"\s*(\(.*\)|\+\d)\s*$")

Tabelas = dict[str, tuple[TabelaResumo, Tabela]]


class TabelaLoader:
    """Guarda em memória as tabelas de sorteio. O livro só muda quando é importado de novo."""

    def __init__(self, knowledge: KnowledgeDatabase) -> None:
        self._knowledge = knowledge
        self._stamp: float | None = None
        self._tables: Tabelas = {}

    def load(self) -> Tabelas:
        if not self._knowledge.available:
            return {}
        stamp = self._knowledge.path.stat().st_mtime
        if stamp != self._stamp:
            with self._knowledge.session() as books:
                self._tables = {summary.id: (summary, table) for summary, table in _read(books)}
            self._stamp = stamp
        return self._tables


class SorteioService:
    def __init__(self, tabelas: Tabelas, catalogo: Catalogo, dado=None) -> None:
        self._tables = tabelas
        self._catalogo = catalogo
        self._die = dado or (lambda lados: random.SystemRandom().randint(1, lados))

    def summaries(self) -> list[TabelaResumo]:
        return [summary for summary, _ in self._tables.values()]

    def open(self, tabela_id: str) -> TabelaDetalhe:
        summary, table = self._find(tabela_id)
        return TabelaDetalhe(
            **summary.model_dump(),
            linhas=[
                LinhaTabela(faixa=_range(item), celulas=item.celulas) for item in table.entradas
            ],
        )

    def draw(self, data: Sortear) -> Sorteio:
        summary, table = self._find(data.tabela)
        return Sorteio(
            tabela=summary,
            resultados=self._draw(table, data.modificador, per_column=data.por_coluna),
        )

    def npc(self, data: GerarPnj) -> PnjGerado:
        """Livro do Mestre, p. 92 a 94 e 116; Livro do Jogador, p. 39."""
        alignment = data.alinhamento or ALINHAMENTOS[self._die(len(ALINHAMENTOS)) - 1]
        makers = {
            "nome": self._name,
            "aparencia": lambda: self._simple("Aparência", "Aparência do PNJ"),
            "personalidade": lambda: self._personality(alignment),
            "segredo": lambda: self._simple("Segredo", "Segredos do PNJ"),
            "atitude": lambda: self._simple("Atitude", "Atitude Inicial"),
        }
        suggestions = []
        for field in dict.fromkeys(data.campos):
            label, text, sources = makers[field]()
            suggestions.append(_suggestion(field, label, text, sources))
        return PnjGerado(
            alinhamento=alignment,
            alinhamento_sorteado=data.alinhamento is None,
            sugestoes=suggestions,
        )

    def treasure(self, data: GerarTesouro) -> Tesouro:
        if data.tipo == "individual":
            money = tesouro.dinheiro_individual(
                data.nd, data.criaturas, self._die, media=data.media
            )
            return Tesouro(dinheiro=money, quantos_itens=None, itens=[], refs=[money.ref])
        money = tesouro.dinheiro_de_covil(data.nd, self._die, media=data.media)
        count = tesouro.quantos_itens(data.nd, self._die)
        return Tesouro(
            dinheiro=money,
            quantos_itens=count,
            itens=[self._item(data) for _ in range(count.total)],
            refs=[money.ref, tesouro.REF_RARIDADE, tesouro.REF_TEMA, tesouro.REF_VALOR],
        )

    # Bastiões

    def magic_items(self) -> dict[str, dict[str, ItemMagico]]:
        """Itens comuns e incomuns de cada tema, que os contratados de um bastião podem criar."""
        found: dict[str, dict[str, ItemMagico]] = {}
        for theme in tesouro.TEMAS:
            found[theme] = {}
            for rarity, title in (("Comum", "Comuns"), ("Incomum", "Incomuns")):
                for summary, table in self._tables.values():
                    if summary.titulo == f"{theme} — {title}":
                        names = [row.celulas[0] for row in table.entradas]
                        found[theme] |= {n: ItemMagico(rarity, self._item_key(n)) for n in names}
        return found

    def draw_titled(self, titulo: str) -> tuple[str, str | None]:
        text = self._draw(self._titled(titulo)[1])[0].texto
        return text, self._item_key(text) if " — " in titulo else None

    # Geradores

    def roll(self, lados: int) -> int:
        return self._die(lados)

    def pick(self, titulo: str, *, per_column: bool = False) -> tuple[str, TabelaResumo]:
        summary, table = self._titled(titulo)
        return " ".join(r.texto for r in self._draw(table, per_column=per_column)), summary

    # Apoio

    def _find(self, tabela_id: str) -> tuple[TabelaResumo, Tabela]:
        found = self._tables.get(tabela_id)
        if found is None:
            raise NotFoundError("Tabela não encontrada.")
        return found

    def _titled(self, titulo: str) -> tuple[TabelaResumo, Tabela]:
        found = next((item for item in self._tables.values() if item[0].titulo == titulo), None)
        if found is None:
            raise ConflictError(
                f"A tabela “{titulo}” não está nos livros importados. "
                "Veja o aviso na Biblioteca de regras."
            )
        return found

    def _draw(
        self, table: Tabela, modifier: int = 0, *, per_column: bool = False
    ) -> list[ResultadoSorteio]:
        def roll() -> int:
            return sum(self._die(table.lados) for _ in range(table.quantos))

        value = roll()
        results = []
        for index, column in enumerate(table.colunas):
            if per_column and index:
                value = roll()
            results.append(
                ResultadoSorteio(
                    coluna=column,
                    texto=table.achar(value + modifier).celulas[index],
                    dado=table.dado,
                    valor=value,
                    modificador=modifier,
                )
            )
        return results

    def _simple(self, label: str, titulo: str) -> tuple[str, str, list[TabelaResumo]]:
        text, summary = self.pick(titulo)
        return label, text, [summary]

    def _name(self) -> tuple[str, str, list[TabelaResumo]]:
        tables = [item for item in self._tables.values() if NOMES.match(item[0].titulo)]
        if len(tables) != 6:
            raise ConflictError("As tabelas de nomes do Livro do Mestre não foram importadas.")
        summary, table = tables[self._die(6) - 1]
        return "Nome", " ".join(r.texto for r in self._draw(table, per_column=True)), [summary]

    def _personality(self, alignment: str) -> tuple[str, str, list[TabelaResumo]]:
        found = [
            self._titled(f"Traços de Personalidade por Alinhamento: {part}")
            for part in dict.fromkeys(alignment.split(" e "))
        ]
        texts = [self._draw(table)[0].texto for _, table in found]
        return "Personalidade", ", ".join(texts), [summary for summary, _ in found]

    def _item(self, data: GerarTesouro) -> ItemSorteado:
        rarity_roll = self._die(100)
        rarity = tesouro.raridade(data.nivel, rarity_roll)
        theme_roll = None if data.tema else self._die(4)
        theme = data.tema or tesouro.tema(theme_roll)
        plural = {"Comum": "Comuns", "Incomum": "Incomuns", "Raro": "Raros",
                  "Muito raro": "Muito Raros", "Lendário": "Lendários"}[rarity]  # fmt: skip
        _, table = self._titled(f"{theme} — {plural}")
        (result,) = self._draw(table)
        return ItemSorteado(
            texto=result.texto, chave=self._item_key(result.texto), raridade=rarity,
            raridade_d100=rarity_roll, tema=theme, tema_d4=theme_roll,
            item_d100=result.valor, valor_po=tesouro.VALOR[rarity],
        )  # fmt: skip

    def _item_key(self, text: str) -> str | None:
        """As tabelas citam a variante: "Pergaminho de magia (2º círculo)", "Armadura +1"."""
        if found := self._catalogo.por_nome("item_magico", text):
            return found.chave
        base = _words(ITEM_VARIANT.sub("", text))
        found = []
        for record in self._catalogo.listar("item_magico"):
            name = _words(record.nome)
            # "Cinturão da força de gigante do fogo" está em "Cinturão da Força de Gigante".
            if f"{base} ".startswith(f"{name} ") or name.startswith((f"{base} +1", f"{base} (")):
                found.append((len(name), record.chave))
        return max(found)[1] if found else None


def quick_numbers() -> Improviso:
    return Improviso(
        cds=[CdTipica(tarefa=tarefa, cd=cd) for tarefa, cd in improviso.CDS],
        dano=[
            FaixaDano(minimo=a, maximo=b, superficial=low, mortal=high)
            for a, b, low, high in improviso.GRAVIDADE
        ],
        ref_cd=improviso.REF_CD,
        ref_dano=improviso.REF_DANO,
    )


def _suggestion(field: CampoPnj, label: str, text: str, sources: list[TabelaResumo]) -> SugestaoPnj:
    return SugestaoPnj(campo=field, rotulo=label, texto=text, fontes=sources)


def _words(name: str) -> str:
    """Sem as preposições, que variam entre a tabela e a descrição do item."""
    return " ".join(word for word in normalizar(name).split() if not PREPOSITION.match(word))


def _range(item: Entrada) -> str:
    if item.minimo == -INFINITO:
        return f"{item.maximo} ou menos"
    if item.maximo == INFINITO:
        return f"{item.minimo} ou mais"
    return str(item.minimo) if item.minimo == item.maximo else f"{item.minimo}-{item.maximo}"


def _read(books) -> Iterator[tuple[TabelaResumo, Tabela]]:
    pages: dict[tuple[str, int], str] = {
        (row.livro_codigo, row.pagina_impressa): _letters(row.texto)
        for row in books.execute(select(Pagina.livro_codigo, Pagina.pagina_impressa, Pagina.texto))
    }
    rows = books.execute(
        select(Secao.id, Secao.livro_codigo, Secao.titulo, Secao.pagina_impressa,
               Secao.blocos)
        .where(Secao.pagina_impressa.is_not(None))
        .order_by(Secao.livro_codigo, Secao.ordem)
    ).all()  # fmt: skip
    for row, following in zip(rows, [*rows[1:], None], strict=True):
        # A tabela pode estar depois do fim do texto da seção, até onde começa a próxima.
        same_book = following is not None and following.livro_codigo == row.livro_codigo
        last = following.pagina_impressa if same_book else row.pagina_impressa
        for index, block in enumerate(_tables(row.blocos)):
            name = _letters(block["titulo"])
            page = next(
                (
                    number
                    for number in range(row.pagina_impressa, last + 1)
                    if name and name in pages.get((row.livro_codigo, number), "")
                ),
                row.pagina_impressa,
            )
            for table in montar(block["colunas"], block["linhas"]):
                title = block["titulo"].rstrip("*") or row.titulo
                if not block["titulo"] and index:
                    title = f"{title}: {', '.join(table.colunas)}"
                if table.grupo:
                    title = f"{title}: {table.grupo}"
                summary = TabelaResumo(
                    id=f"{row.id}-{index}-{table.grupo}".rstrip("-"),
                    titulo=title,
                    secao=row.titulo,
                    dado=table.dado,
                    colunas=table.colunas,
                    ref=Ref(row.livro_codigo, page),
                )
                yield summary, table


def _letters(text: str) -> str:
    """Só letras e números, para achar um título que o PDF quebrou em linhas."""
    return re.sub(r"[^a-z0-9]", "", normalizar(text))


def _tables(blocks: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    for block in blocks:
        if block["tipo"] == "tabela":
            yield block
        elif block["tipo"] == "quadro":
            yield from _tables(block["blocos"])
