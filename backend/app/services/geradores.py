from collections.abc import Callable

from app.core.errors import InvalidDataError
from app.rules_engine import lugares
from app.schemas.sorteio import CampoPnj, Gerado, Gerar, GerarPnj, Sugestao
from app.services.sorteios import SorteioService

GANCHOS = ("Ganchos de Patrono", "Ganchos Sobrenaturais", "Ganchos do Acaso")
Fazer = Callable[[], Sugestao]


class GeradorService:
    """Junta tabelas do Livro do Mestre em ideias de aventura e de lugar.

    O que o livro não põe em uma tabela sai com `nota`, para não passar por oficial.
    """

    def __init__(self, sorteios: SorteioService) -> None:
        self._sorteios = sorteios

    def generate(self, data: Gerar) -> Gerado:
        makers = {
            "aventura": self._adventure,
            "assentamento": self._settlement,
            "taverna": self._tavern,
            "masmorra": self._dungeon,
        }[data.tipo](data)
        chosen = list(makers) if data.campos is None else list(dict.fromkeys(data.campos))
        if unknown := [campo for campo in chosen if campo not in makers]:
            raise InvalidDataError(f"O campo “{unknown[0]}” não existe neste gerador.")
        return Gerado(tipo=data.tipo, sugestoes=[makers[campo]() for campo in chosen])

    def _adventure(self, data: Gerar) -> dict[str, Fazer]:
        low, high = lugares.estagio(data.nivel)

        def hook() -> Sugestao:
            title = GANCHOS[self._sorteios.roll(len(GANCHOS)) - 1]
            return self._table("gancho", title.replace("Ganchos", "Gancho"), title)

        return {
            "situacao": lambda: self._table(
                "situacao",
                f"Situação, níveis {low} a {high}",
                f"Situações de Aventura dos Níveis {low} a {high}",
            ),
            "gancho": hook,
            "climax": lambda: self._table("climax", "Clímax", "Clímax da Aventura"),
        }

    def _settlement(self, data: Gerar) -> dict[str, Fazer]:
        def size() -> Sugestao:
            names = list(lugares.ASSENTAMENTOS)
            name = data.tamanho or names[self._sorteios.roll(len(names)) - 1]
            people, price = lugares.ASSENTAMENTOS[name]
            return Sugestao(
                campo="tamanho",
                rotulo="Tamanho",
                texto=f"{name}. População: {people[0].lower()}{people[1:]}. "
                f"O item mais caro à venda custa até {price:,} PO.".replace(",", "."),
                ref=lugares.REF_ASSENTAMENTO,
                nota="" if data.tamanho else "Tamanho sorteado sem tabela do livro",
            )

        def shop(index: int) -> Fazer:
            field, label = f"loja-{index}", f"Loja {index}"
            return lambda: self._table(field, label, "Lojas Aleatórias")

        return {
            "tamanho": size,
            "traco": lambda: self._table("traco", "Traço definidor", "Traços Definidores"),
            "fama": lambda: self._table("fama", "Conhecido por", "Reivindicações de Fama"),
            "calamidade": lambda: self._table(
                "calamidade", "Calamidade atual", "Calamidades Atuais"
            ),
            "lider": lambda: self._table("lider", "Líder local", "Líderes Locais"),
            "taverna": lambda: self._tavern_name("taverna", "Taverna"),
            **{f"loja-{index}": shop(index) for index in range(1, data.quantos + 1)},
        }

    def _tavern(self, _data: Gerar) -> dict[str, Fazer]:
        def owner(field: CampoPnj, label: str) -> Fazer:
            def make() -> Sugestao:
                (found,) = self._sorteios.npc(GerarPnj(campos=[field])).sugestoes
                return Sugestao(
                    campo=field, rotulo=label, texto=found.texto, ref=found.fontes[0].ref
                )

            return make

        return {
            "taverna": lambda: self._tavern_name("taverna", "Nome da taverna"),
            "nome": owner("nome", "Quem cuida do lugar"),
            "aparencia": owner("aparencia", "Aparência"),
            "personalidade": owner("personalidade", "Personalidade"),
            "segredo": owner("segredo", "Segredo"),
        }

    def _dungeon(self, data: Gerar) -> dict[str, Fazer]:
        def area(index: int) -> Fazer:
            def make() -> Sugestao:
                room = lugares.COMODOS[self._sorteios.roll(len(lugares.COMODOS)) - 1]
                found = self._table(f"area-{index}", f"Área {index}: {room}", "Estados de Ruína")
                note = f"Cômodo sorteado da lista da p. {lugares.REF_COMODO.pagina}, sem tabela"
                return found.model_copy(update={"nota": note})

            return make

        return {
            "peculiaridade": lambda: self._table(
                "peculiaridade", "Peculiaridade", "Peculiaridades da Masmorra"
            ),
            "relacao": lambda: self._table(
                "relacao", "Relação entre os monstros", "Relações entre os Monstros"
            ),
            **{f"area-{index}": area(index) for index in range(1, data.quantos + 1)},
        }

    def _tavern_name(self, field: str, label: str) -> Sugestao:
        return self._table(field, label, "Nomes de Tavernas", per_column=True)

    def _table(self, field: str, label: str, titulo: str, *, per_column: bool = False) -> Sugestao:
        text, source = self._sorteios.pick(titulo, per_column=per_column)
        return Sugestao(campo=field, rotulo=label, texto=text, ref=source.ref)
