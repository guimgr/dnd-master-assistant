import uuid

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidDataError, NotFoundError
from app.models import Calendario, Entidade
from app.rules_engine import calendario as regras
from app.rules_engine.calendario import Calendario as Estado
from app.rules_engine.calendario import Data, Marco
from app.schemas.calendario import (
    Avancar,
    CalendarioCriar,
    CalendarioDetalhe,
    CalendarioEditar,
    CalendarioVisivel,
    DataPedida,
    DiaDoMes,
    DiaVisto,
    Estrutura,
    FaseDaLua,
    MarcoPedido,
    MarcoVisto,
    MesVisto,
    Ocorrencia,
    PassagemVista,
)
from app.services.registro import active_campaign, record

STATE = TypeAdapter(Estado)
LIMITE_MARCOS = 500
LIMITE_REGISTRO = 200
PROXIMOS = 10


class CalendarioService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def open(
        self, campanha_id: str, ano: int | None = None, periodo: int | None = None
    ) -> CalendarioDetalhe | None:
        active_campaign(self._session, campanha_id)
        item = self._find(campanha_id)
        if item is None:
            return None
        return self._detail(item, _load(item), ano=ano, periodo=periodo)

    def create(self, campanha_id: str, data: CalendarioCriar) -> CalendarioDetalhe:
        active_campaign(self._session, campanha_id)
        if self._find(campanha_id):
            raise ConflictError("Esta campanha já tem um calendário.")
        state = regras.MODELOS[data.modelo]()
        state.hoje = data.ano * regras.dias_do_ano(state)
        item = Calendario(campanha_id=campanha_id, estado=_dump(state))
        self._session.add(item)
        self._session.flush()
        record(self._session, item, "criar", {}, data.model_dump())
        return self._detail(item, state)

    def update(self, campanha_id: str, data: CalendarioEditar) -> CalendarioDetalhe:
        item, state = self._get(campanha_id)
        if data.hoje:
            state.hoje = _day(state, data.hoje)
        if data.visivel is not None:
            state.visivel = data.visivel
        return self._save(item, state)

    def restructure(self, campanha_id: str, data: Estrutura) -> CalendarioDetalhe:
        """Troca meses, semana, estações e luas. O estado anterior fica no histórico."""
        item, before = self._get(campanha_id)
        after = STATE.validate_python(
            _dump(before) | data.model_dump(exclude={"luas"}) | {"luas": []}
        )
        regras.trocar_estrutura(before, after)
        after.luas = [
            regras.Lua(lua.nome, lua.ciclo, _day(after, lua.cheia) if lua.cheia else None)
            for lua in data.luas
        ]
        for season in after.estacoes:
            season.dia = min(season.dia, after.periodos[season.periodo].dias)
        after.origem = _origin(before, after)
        record(self._session, item, "editar", item.estado, {"nome": data.nome})
        return self._save(item, after)

    def advance(self, campanha_id: str, data: Avancar) -> CalendarioDetalhe:
        item, state = self._get(campanha_id)
        if not data.dias:
            raise InvalidDataError("Diga quantos dias passaram.")
        if state.hoje + data.dias < 0:
            raise InvalidDataError("O calendário começa no ano 0.")
        found = regras.avancar(state, data.dias, data.motivo)
        del state.registro[:-LIMITE_REGISTRO]
        # `faltam` conta a partir da nova data: o que ficou para trás é negativo.
        return self._save(item, state, happened=[_occurrence(state, *pair) for pair in found])

    # Datas marcadas

    def add_mark(self, campanha_id: str, data: MarcoPedido) -> CalendarioDetalhe:
        item, state = self._get(campanha_id)
        if len(state.marcos) >= LIMITE_MARCOS:
            raise ConflictError(f"O calendário aceita até {LIMITE_MARCOS} datas marcadas.")
        state.marcos.append(self._mark(item, state, uuid.uuid4().hex[:12], data))
        return self._save(item, state)

    def update_mark(self, campanha_id: str, marco_id: str, data: MarcoPedido) -> CalendarioDetalhe:
        item, state = self._get(campanha_id)
        index = _index(state, marco_id)
        state.marcos[index] = self._mark(item, state, marco_id, data)
        return self._save(item, state)

    def remove_mark(self, campanha_id: str, marco_id: str) -> CalendarioDetalhe:
        item, state = self._get(campanha_id)
        index = _index(state, marco_id)
        record(self._session, item, "excluir", {"marco": item.estado["marcos"][index]}, {})
        del state.marcos[index]
        return self._save(item, state)

    # Visão dos jogadores

    def for_players(self, campanha_id: str) -> CalendarioVisivel | None:
        item = self._find(campanha_id)
        if item is None:
            return None
        state = _load(item)
        marks = [marco for marco in state.marcos if marco.visivel]
        if not state.visivel and not marks:
            return None
        return CalendarioVisivel(
            hoje=regras.por_extenso(state, state.hoje) if state.visivel else None,
            estacao=regras.estacao(state, state.hoje) if state.visivel else None,
            marcos=[
                f"{marco.titulo}: {regras.por_extenso(state, _next(state, marco))}"
                for marco in sorted(marks, key=lambda marco: _next(state, marco))
            ],
        )

    # Apoio

    def _find(self, campanha_id: str) -> Calendario | None:
        return self._session.scalar(select(Calendario).where(Calendario.campanha_id == campanha_id))

    def _get(self, campanha_id: str) -> tuple[Calendario, Estado]:
        active_campaign(self._session, campanha_id)
        item = self._find(campanha_id)
        if item is None:
            raise NotFoundError("Esta campanha ainda não tem calendário.")
        return item, _load(item)

    def _save(
        self, item: Calendario, state: Estado, happened: list[Ocorrencia] | None = None
    ) -> CalendarioDetalhe:
        item.estado = _dump(state)
        self._session.flush()
        return self._detail(item, state, happened=happened)

    def _mark(self, item: Calendario, state: Estado, marco_id: str, data: MarcoPedido) -> Marco:
        if data.entidade_id and data.entidade_id not in self._names(item.campanha_id):
            raise InvalidDataError("Só é possível ligar o que está na mesma campanha.")
        values = data.model_dump(exclude={"data"})
        return Marco(id=marco_id, dia=_day(state, data.data), **values)

    def _names(self, campanha_id: str) -> dict[str, str]:
        rows = self._session.execute(
            select(Entidade.id, Entidade.nome).where(
                Entidade.campanha_id == campanha_id, Entidade.excluido_em.is_(None)
            )
        )
        return {row.id: row.nome for row in rows}

    def _detail(
        self,
        item: Calendario,
        state: Estado,
        *,
        ano: int | None = None,
        periodo: int | None = None,
        happened: list[Ocorrencia] | None = None,
    ) -> CalendarioDetalhe:
        today = regras.para_data(state, state.hoje)
        if ano is None or periodo is None or periodo >= len(state.periodos):
            ano, periodo = today.ano, today.periodo
        names = self._names(item.campanha_id)
        return CalendarioDetalhe(
            campanha_id=item.campanha_id,
            calendario=state,
            hoje=_see(state, state.hoje),
            mes=_month(state, ano, periodo),
            marcos=[
                MarcoVisto(
                    marco=marco,
                    data=regras.para_data(state, marco.dia),
                    texto=regras.por_extenso(state, marco.dia),
                    entidade=names.get(marco.entidade_id or ""),
                )
                for marco in sorted(state.marcos, key=lambda marco: marco.dia)
            ],
            proximos=_upcoming(state),
            aconteceu=happened or [],
            registro=[
                PassagemVista(
                    texto=regras.por_extenso(state, step.dia), dias=step.dias, motivo=step.motivo
                )
                for step in reversed(state.registro)
            ],
            luas_cheias=[
                None if lua.cheia is None else regras.para_data(state, lua.cheia)
                for lua in state.luas
            ],
            ref=regras.REF_GREYHAWK if state.origem == "greyhawk" else regras.REF_TEMPO,
        )


def _origin(before: Estado, after: Estado) -> str:
    """Dizer quando a lua fica cheia não muda o modelo; mexer no resto muda."""
    if before.origem not in regras.MODELOS:
        return "proprio"

    def shape(state: Estado) -> tuple:
        moons = [(lua.nome, lua.ciclo) for lua in state.luas]
        return state.nome, state.periodos, state.semana, state.estacoes, moons

    same = shape(after) == shape(regras.MODELOS[before.origem]())
    return before.origem if same else "proprio"


def _load(item: Calendario) -> Estado:
    return STATE.validate_python(item.estado)


def _dump(state: Estado) -> dict:
    return STATE.dump_python(state, mode="json")


def _day(state: Estado, data: DataPedida) -> int:
    if data.periodo >= len(state.periodos) or data.numero > state.periodos[data.periodo].dias:
        raise InvalidDataError("Esta data não existe no calendário.")
    return regras.para_dia(state, Data(data.ano, data.periodo, data.numero))


def _index(state: Estado, marco_id: str) -> int:
    for index, marco in enumerate(state.marcos):
        if marco.id == marco_id:
            return index
    raise NotFoundError("Data marcada não encontrada.")


def _see(state: Estado, dia: int) -> DiaVisto:
    weekday = regras.dia_da_semana(state, dia)
    return DiaVisto(
        dia=dia,
        data=regras.para_data(state, dia),
        texto=regras.por_extenso(state, dia),
        semana=None if weekday is None else state.semana[weekday],
        estacao=regras.estacao(state, dia),
        luas=[FaseDaLua(nome=lua.nome, fase=regras.fase(lua, dia)) for lua in state.luas],
    )


def _month(state: Estado, ano: int, periodo: int) -> MesVisto:
    period = state.periodos[periodo]
    first = regras.para_dia(state, Data(ano, periodo, 1))
    last = first + period.dias - 1
    marks: dict[int, list[str]] = {}
    for marco in state.marcos:
        # O que começou antes do mês ainda pode estar acontecendo.
        for start in regras.ocorrencias(state, marco, first - marco.duracao + 1, last):
            for day in range(max(start, first), min(start + marco.duracao - 1, last) + 1):
                marks.setdefault(day, []).append(marco.titulo)
    return MesVisto(
        ano=ano,
        periodo=periodo,
        nome=period.nome,
        festival=period.festival,
        comeca_em=regras.dia_da_semana(state, first),
        dias=[
            DiaDoMes(
                dia=day,
                numero=day - first + 1,
                marcos=marks.get(day, []),
                luas=[
                    FaseDaLua(nome=lua.nome, fase=phase)
                    for lua in state.luas
                    if (phase := _turning(lua, day))
                ],
            )
            for day in range(first, last + 1)
        ],
    )


def _turning(lua: regras.Lua, dia: int) -> str | None:
    """Só o dia exato em que a lua fica cheia ou nova."""
    if lua.cheia is None:
        return None
    return {0: "Cheia", lua.ciclo // 2: "Nova"}.get((dia - lua.cheia) % lua.ciclo)


def _next(state: Estado, marco: Marco) -> int:
    """O começo da vez atual ou da próxima. Sem repetição, a própria data."""
    if marco.repete == "nunca":
        return marco.dia
    step = regras.dias_do_ano(state) if marco.repete == "ano" else marco.a_cada
    start = state.hoje - marco.duracao + 1
    return regras.ocorrencias(state, marco, start, max(start, marco.dia) + step)[0]


def _upcoming(state: Estado) -> list[Ocorrencia]:
    found = [(marco, _next(state, marco)) for marco in state.marcos]
    alive = [pair for pair in found if pair[1] + pair[0].duracao > state.hoje]
    alive.sort(key=lambda pair: pair[1])
    return [_occurrence(state, *pair) for pair in alive[:PROXIMOS]]


def _occurrence(state: Estado, marco: Marco, dia: int) -> Ocorrencia:
    return Ocorrencia(
        marco_id=marco.id,
        titulo=marco.titulo,
        dia=dia,
        texto=regras.por_extenso(state, dia),
        faltam=dia - state.hoje,
    )
