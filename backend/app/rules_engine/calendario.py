"""O tempo no mundo da campanha. Livro do Mestre, p. 142, 145 e 146.

Um dia é um número contado desde o começo do ano 0. As datas saem dele.
"""

from dataclasses import dataclass, field

from app.rules_engine.base import Ref

REF_TEMPO = Ref("dmg", 142)
REF_GREYHAWK = Ref("dmg", 146)
FASES = (
    "Cheia", "Minguante gibosa", "Quarto minguante", "Minguante",
    "Nova", "Crescente", "Quarto crescente", "Crescente gibosa",
)  # fmt: skip


@dataclass
class Periodo:
    """Um mês, ou um festival que fica fora dos meses e dos dias da semana."""

    nome: str
    dias: int
    festival: bool = False


@dataclass
class Estacao:
    nome: str
    # Onde começa: posição do período no ano e dia dele.
    periodo: int
    dia: int = 1


@dataclass
class Lua:
    nome: str
    ciclo: int
    # Um dia qualquer de lua cheia. Vazio até alguém dizer.
    cheia: int | None = None


@dataclass
class Marco:
    """Uma data marcada: festival, prazo, chegada de uma tropa."""

    id: str
    titulo: str
    dia: int
    duracao: int = 1
    # "nunca", "ano" ou "dias"
    repete: str = "nunca"
    a_cada: int = 0
    notas: str = ""
    visivel: bool = False
    entidade_id: str | None = None


@dataclass
class Passagem:
    # O dia em que o grupo chegou.
    dia: int
    dias: int
    motivo: str = ""


@dataclass
class Calendario:
    nome: str
    # "greyhawk" é o do livro. Mudado pela mesa, vira "proprio".
    origem: str
    periodos: list[Periodo]
    semana: list[str]
    estacoes: list[Estacao] = field(default_factory=list)
    luas: list[Lua] = field(default_factory=list)
    hoje: int = 0
    # Se os jogadores veem a data de hoje.
    visivel: bool = False
    marcos: list[Marco] = field(default_factory=list)
    registro: list[Passagem] = field(default_factory=list)


@dataclass(frozen=True)
class Data:
    ano: int
    # Posição do período no ano, a partir de 0.
    periodo: int
    numero: int


def greyhawk() -> Calendario:
    def month(nome: str) -> Periodo:
        return Periodo(nome, 28)

    def festival(nome: str) -> Periodo:
        return Periodo(f"Festival {nome}", 6, festival=True)

    return Calendario(
        nome="Calendário de Greyhawk",
        origem="greyhawk",
        periodos=[
            festival("da Escassez"), month("Buscafogo"), month("Preparação"), month("Indafrio"),
            festival("do Crescimento"), month("Plantio"), month("Revoada"), month("Solário"),
            festival("da Abundância"), month("Ceifário"), month("Deífico"), month("Colheita"),
            festival("do Preparo"), month("Fortifício"), month("Sazonado"), month("Sol Minguante"),
        ],
        semana=[
            "Estelárdio", "Solárdio", "Lunárdio", "Divinárdio", "Aquárdio", "Terrárdio", "Libértio",
        ],
        # No diagrama da p. 146, cada estação muda no meio de um mês.
        estacoes=[
            Estacao("Primavera", 2, 15), Estacao("Verão", 6, 15), Estacao("Outono", 10, 15),
            Estacao("Inverno", 14, 15),
        ],
        # p. 145: Celene fica cheia nos quatro festivais. O livro não diz quando Luna fica.
        luas=[Lua("Luna", 28), Lua("Celene", 90, cheia=3)],
    )  # fmt: skip


def comum() -> Calendario:
    """Os nomes que todos conhecem, como a p. 145 sugere. Sem anos bissextos."""
    meses = (
        ("Janeiro", 31), ("Fevereiro", 28), ("Março", 31), ("Abril", 30), ("Maio", 31),
        ("Junho", 30), ("Julho", 31), ("Agosto", 31), ("Setembro", 30), ("Outubro", 31),
        ("Novembro", 30), ("Dezembro", 31),
    )  # fmt: skip
    return Calendario(
        nome="Calendário comum",
        origem="comum",
        periodos=[Periodo(nome, dias) for nome, dias in meses],
        semana=["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"],
    )


MODELOS = {"greyhawk": greyhawk, "comum": comum}


def dias_do_ano(calendario: Calendario) -> int:
    return sum(periodo.dias for periodo in calendario.periodos)


def para_data(calendario: Calendario, dia: int) -> Data:
    ano, resto = divmod(dia, dias_do_ano(calendario))
    for index, periodo in enumerate(calendario.periodos):
        if resto < periodo.dias:
            return Data(ano, index, resto + 1)
        resto -= periodo.dias
    raise AssertionError("O resto é sempre menor que o ano.")


def para_dia(calendario: Calendario, data: Data) -> int:
    """Uma data que não existe cai no último dia do período, ou no último período."""
    index = min(data.periodo, len(calendario.periodos) - 1)
    numero = min(data.numero, calendario.periodos[index].dias)
    before = sum(periodo.dias for periodo in calendario.periodos[:index])
    return data.ano * dias_do_ano(calendario) + before + numero - 1


def dia_da_semana(calendario: Calendario, dia: int) -> int | None:
    """Posição na semana. Os festivais ficam fora dela (p. 145 e 146)."""
    data = para_data(calendario, dia)
    if not calendario.semana or calendario.periodos[data.periodo].festival:
        return None
    normal = [0 if periodo.festival else periodo.dias for periodo in calendario.periodos]
    count = data.ano * sum(normal) + sum(normal[: data.periodo]) + data.numero - 1
    return count % len(calendario.semana)


def estacao(calendario: Calendario, dia: int) -> str | None:
    if not calendario.estacoes:
        return None
    data = para_data(calendario, dia)
    ordered = sorted(calendario.estacoes, key=lambda item: (item.periodo, item.dia))
    begun = [item for item in ordered if (item.periodo, item.dia) <= (data.periodo, data.numero)]
    # Antes da primeira do ano, ainda vale a última do ano passado.
    return (begun or ordered)[-1].nome


def fase(lua: Lua, dia: int) -> str | None:
    if lua.cheia is None:
        return None
    age = (dia - lua.cheia) % lua.ciclo
    # Arredonda para a fase mais próxima, só com inteiros.
    return FASES[(2 * 8 * age + lua.ciclo) // (2 * lua.ciclo) % 8]


def por_extenso(calendario: Calendario, dia: int) -> str:
    data = para_data(calendario, dia)
    nome = calendario.periodos[data.periodo].nome
    if calendario.periodos[data.periodo].festival:
        return f"{nome}, dia {data.numero}, ano {data.ano}"
    return f"{data.numero} de {nome}, ano {data.ano}"


def ocorrencias(calendario: Calendario, marco: Marco, inicio: int, fim: int) -> list[int]:
    """Os dias entre `inicio` e `fim`, inclusive, em que o marco começa."""
    if marco.repete == "nunca":
        return [marco.dia] if inicio <= marco.dia <= fim else []
    step = dias_do_ano(calendario) if marco.repete == "ano" else marco.a_cada
    first = marco.dia
    if first < inicio:
        first += -(-(inicio - first) // step) * step
    return list(range(first, fim + 1, step))


def avancar(calendario: Calendario, dias: int, motivo: str) -> list[tuple[Marco, int]]:
    """Muda a data de hoje e devolve o que começou no caminho, em ordem."""
    before = calendario.hoje
    calendario.hoje = before + dias
    calendario.registro.append(Passagem(calendario.hoje, dias, motivo))
    found = [
        (marco, dia)
        for marco in calendario.marcos
        for dia in ocorrencias(calendario, marco, before + 1, calendario.hoje)
    ]
    return sorted(found, key=lambda item: item[1])


def trocar_estrutura(antes: Calendario, depois: Calendario) -> None:
    """Mantém as datas quando o tamanho de um mês ou do ano muda."""

    def move(dia: int) -> int:
        return para_dia(depois, para_data(antes, dia))

    depois.hoje = move(depois.hoje)
    for marco in depois.marcos:
        marco.dia = move(marco.dia)
    for passagem in depois.registro:
        passagem.dia = move(passagem.dia)
    for lua in depois.luas:
        if lua.cheia is not None:
            lua.cheia = move(lua.cheia)
