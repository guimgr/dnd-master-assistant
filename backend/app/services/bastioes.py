import random
import uuid
from collections.abc import Callable
from typing import Any

from pydantic import TypeAdapter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Bastiao, BastiaoTurno, Personagem
from app.models.base import utc_now
from app.rules_engine import bastiao as regras
from app.rules_engine import dinheiro, eventos_bastiao
from app.rules_engine.bastiao import Bastiao as Estado
from app.rules_engine.bastiao import Instalacao, Obra
from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.eventos_bastiao import Evento
from app.rules_engine.ordens import OPCOES, PO, Contexto, OrdemInvalida, emitir
from app.rules_engine.tipos import Calculo
from app.schemas.bastiao import (
    Ampliar,
    BastiaoCriar,
    BastiaoDetalhe,
    BastiaoEditar,
    BastiaoResumo,
    Funcao,
    InstalacaoDisponivel,
    InstalacaoEditar,
    InstalacaoNova,
    NotasDoTurno,
    NovaMuralha,
    OpcaoDeOrdem,
    OrdemDada,
    PreparoDaInstalacao,
    ResponderEvento,
    TurnoDetalhe,
    TurnoNovo,
)
from app.schemas.personagem import FichaDados, ItemInventario
from app.services.personagens import PersonagemService
from app.services.registro import apply_changes, record
from app.services.sorteios import SorteioService

STATE = TypeAdapter(Estado)
EVENTS = TypeAdapter(list[Evento])
CATEGORY = "instalacao_bastiao"
Disponiveis = list[InstalacaoDisponivel]
Turnos = list[BastiaoTurno]
Ordens = list[OrdemDada]
Registros = list[dict[str, Any]]


class BastiaoService:
    def __init__(
        self,
        session: Session,
        catalogo: Catalogo,
        personagens: PersonagemService,
        sorteios: SorteioService,
        dado: Callable[[int], int] | None = None,
    ) -> None:
        self._session = session
        self._catalogo = catalogo
        self._personagens = personagens
        self._sorteios = sorteios
        self._die = dado or (lambda lados: random.SystemRandom().randint(1, lados))

    # Consulta

    def list(self, *, excluidos: bool = False) -> list[BastiaoResumo]:
        removed = Bastiao.excluido_em
        query = (
            select(Bastiao)
            .join(Personagem, Personagem.id == Bastiao.personagem_id)
            .where(
                Personagem.excluido_em.is_(None),
                removed.is_not(None) if excluidos else removed.is_(None),
            )
            .order_by(Bastiao.nome)
        )
        return [BastiaoResumo(**self._summary(item)) for item in self._session.scalars(query)]

    def open(self, bastiao_id: str) -> BastiaoDetalhe:
        return self._detail(self._find(bastiao_id))

    def available(self, personagem_id: str) -> Disponiveis:
        """Instalações que este personagem pode ter, antes mesmo de fundar o bastião."""
        return self._available(self._personagens.sheet(personagem_id)[1])

    # Fundar e ajustar

    def create(self, data: BastiaoCriar) -> BastiaoDetalhe:
        self._personagens.sheet(data.personagem_id)
        current = select(Bastiao.id).where(
            Bastiao.personagem_id == data.personagem_id, Bastiao.excluido_em.is_(None)
        )
        if self._session.scalar(current):
            raise ConflictError("Este personagem já tem um bastião.")
        state = Estado(
            instalacoes=[Instalacao(_id(), item.nome, None, item.espaco) for item in data.basicas]
            + [regras.abrir_especial(_id(), self._facility(chave)) for chave in data.especiais]
        )
        bastiao = Bastiao(
            personagem_id=data.personagem_id, nome=data.nome, estado=_dump(state), descricao=""
        )
        self._session.add(bastiao)
        self._session.flush()
        record(
            self._session, bastiao, "criar", {}, {"nome": data.nome, "estado": bastiao.estado}
        )
        return self._detail(bastiao)

    def update(self, bastiao_id: str, data: BastiaoEditar) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        sent = {
            key: getattr(data, key)
            for key in data.model_fields_set
            if getattr(data, key) is not None
        }
        own = {key: sent.pop(key) for key in ("nome", "descricao") if key in sent}
        for key, value in sent.items():
            setattr(state, key, value)
        apply_changes(self._session, bastiao, {**own, "estado": _dump(state)})
        return self._detail(bastiao)

    def delete(self, bastiao_id: str) -> BastiaoDetalhe:
        bastiao, _ = self._get_active(bastiao_id)
        bastiao.excluido_em = utc_now()
        record(self._session, bastiao, "excluir", {}, {})
        self._session.flush()
        return self._detail(bastiao)

    def restore(self, bastiao_id: str) -> BastiaoDetalhe:
        bastiao = self._find(bastiao_id)
        if bastiao.excluido_em is None:
            raise ConflictError("Este bastião não está na lixeira.")
        other = select(Bastiao.id).where(
            Bastiao.personagem_id == bastiao.personagem_id, Bastiao.excluido_em.is_(None)
        )
        if self._session.scalar(other):
            raise ConflictError("Este personagem já tem outro bastião.")
        bastiao.excluido_em = None
        record(self._session, bastiao, "restaurar", {}, {})
        self._session.flush()
        return self._detail(bastiao)

    # Instalações e obras

    def add_facility(self, bastiao_id: str, data: InstalacaoNova) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        if data.chave:
            state.instalacoes.append(regras.abrir_especial(_id(), self._facility(data.chave)))
            return self._store(bastiao, state)
        name = data.nome or "Instalação"
        if not data.construir:
            state.instalacoes.append(Instalacao(_id(), name, None, data.espaco))
            return self._store(bastiao, state)
        cost, days = regras.orcar_obra("construir", data.espaco, 0)
        state.obras.append(Obra(_id(), "construir", name, data.espaco, days, days))
        return self._store(bastiao, state, -cost * PO if data.descontar else 0)

    def edit_facility(
        self, bastiao_id: str, instalacao_id: str, data: InstalacaoEditar
    ) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        item = self._get_facility(state, instalacao_id)
        for field in data.model_fields_set:
            if (value := getattr(data, field)) is not None:
                setattr(item, field, value)
        return self._store(bastiao, state)

    def remove_facility(self, bastiao_id: str, instalacao_id: str) -> BastiaoDetalhe:
        """Trocar de instalação ao subir de nível (p. 335). O histórico guarda a que saiu."""
        bastiao, state = self._get_active(bastiao_id)
        state.instalacoes.remove(self._get_facility(state, instalacao_id))
        for defender in state.defensores:
            if defender.instalacao_id == instalacao_id:
                defender.instalacao_id = None
        state.obras = [work for work in state.obras if work.instalacao_id != instalacao_id]
        return self._store(bastiao, state)

    def enlarge(self, bastiao_id: str, instalacao_id: str, data: Ampliar) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        item = self._get_facility(state, instalacao_id)
        if item.chave:
            upgrade = regras.AMPLIAR_ESPECIAL.get(item.tipo)
            if upgrade is None or item.ampliada:
                raise ConflictError(f"{item.nome} não pode ser ampliada.")
            # O livro dá o custo, mas não o tempo: a ampliação vale na hora.
            cost, staff = upgrade
            item.ampliada, item.espaco = True, "Vasto"
            item.contratados += staff
        else:
            if any(work.instalacao_id == item.id for work in state.obras):
                raise ConflictError(f"{item.nome} já está em obras.")
            budget = regras.orcar_obra("ampliar", item.espaco, 0)
            if budget is None:
                raise ConflictError(f"{item.nome} já tem o maior espaço.")
            cost, days = budget
            larger = regras.ESPACOS[regras.ESPACOS.index(item.espaco) + 1]
            state.obras.append(Obra(_id(), "ampliar", item.nome, larger, days, days, item.id))
        return self._store(bastiao, state, -cost * PO if data.descontar else 0)

    def build_wall(self, bastiao_id: str, data: NovaMuralha) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        cost, days = regras.orcar_obra("muralha", "", data.quadrados)
        state.obras.append(
            Obra(_id(), "muralha", "Muralha defensiva", "", days, days, quadrados=data.quadrados)
        )
        return self._store(bastiao, state, -cost * PO if data.descontar else 0)

    def cancel_work(self, bastiao_id: str, obra_id: str) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        left = [work for work in state.obras if work.id != obra_id]
        if len(left) == len(state.obras):
            raise NotFoundError("Obra não encontrada.")
        state.obras = left
        return self._store(bastiao, state)

    def cancel_order(self, bastiao_id: str, instalacao_id: str) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        self._get_facility(state, instalacao_id).trabalho = None
        return self._store(bastiao, state)

    def claim(self, bastiao_id: str, guardado_id: str, quantidade: int) -> BastiaoDetalhe:
        """Leva do bastião para o inventário do dono."""
        bastiao, state = self._get_active(bastiao_id)
        item = next((item for item in state.guardados if item.id == guardado_id), None)
        if item is None:
            raise NotFoundError("Este item não está guardado no bastião.")
        if quantidade > item.quantidade:
            raise ConflictError(f"Há {item.quantidade} no bastião.")
        item.quantidade -= quantidade
        if not item.quantidade:
            state.guardados.remove(item)
        self._personagens.receive_item(
            bastiao.personagem_id,
            ItemInventario(
                id=uuid.uuid4().hex[:12], nome=item.nome[:120], chave=item.chave,
                quantidade=quantidade, notas=item.notas[:120],
            ),
        )  # fmt: skip
        return self._store(bastiao, state)

    # Turnos

    def take_turn(self, bastiao_id: str, data: TurnoNovo) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        turns = self._turns(bastiao)
        if turns and _pending(turns[-1]):
            raise ConflictError("Resolva o evento do último turno antes de começar outro.")
        if data.modo != "ordens" and data.ordens:
            raise ConflictError("Com a ordem zelar, nenhuma outra ordem é dada neste turno.")
        number = len(turns) + 1
        context = self._context(bastiao, state)
        watch = data.modo != "ordens"
        try:
            orders = self._give_orders(context, number, data)
            results = eventos_bastiao.passar_dias(
                context, number, data.dias,
                zelar=watch, trabalhos_continuam=data.trabalhos_continuam,
            )  # fmt: skip
            events = (
                [eventos_bastiao.sortear_evento(context, number, data.evento_d100)]
                if watch
                else []
            )
        except OrdemInvalida as error:
            raise ConflictError(str(error)) from error
        cost = sum(order["custo_pc"] for order in orders)
        self._session.add(
            BastiaoTurno(
                bastiao_id=bastiao.id, numero=number, dias=data.dias, zelar=watch,
                ausente=data.modo == "ausente", ordens=orders,
                resultados=[{"instalacao": name, "textos": texts} for name, texts in results],
                eventos=EVENTS.dump_python(events, mode="json"),
                custo_pc=cost, renda_pc=context.renda_pc, notas="",
            )
        )  # fmt: skip
        self._pay(bastiao, -cost, context.renda_pc, data.descontar)
        return self._store(bastiao, state)

    def quote(self, bastiao_id: str, data: TurnoNovo) -> Ordens:
        """Quanto custam e demoram as ordens, sem gravar nada."""
        bastiao, state = self._get_active(bastiao_id)
        number = len(self._turns(bastiao)) + 1
        try:
            orders = self._give_orders(self._context(bastiao, state), number, data)
        except OrdemInvalida as error:
            raise ConflictError(str(error)) from error
        return [OrdemDada(**order) for order in orders]

    def answer_event(
        self, bastiao_id: str, turno_id: str, data: ResponderEvento
    ) -> BastiaoDetalhe:
        bastiao, state = self._get_active(bastiao_id)
        turn = self._get_turn(bastiao, turno_id)
        events = EVENTS.validate_python(turn.eventos)
        if not _pending(turn):
            raise ConflictError("Este evento já foi resolvido.")
        context = self._context(bastiao, state)
        try:
            paid, following = eventos_bastiao.resolver(
                context, turn.numero, events[-1], data.resposta
            )
        except OrdemInvalida as error:
            raise ConflictError(str(error)) from error
        if following:
            events.append(following)
        turn.eventos = EVENTS.dump_python(events, mode="json")
        turn.custo_pc += paid
        turn.renda_pc += context.renda_pc
        self._pay(bastiao, -paid, context.renda_pc, data.descontar)
        return self._store(bastiao, state)

    def write_notes(self, bastiao_id: str, turno_id: str, data: NotasDoTurno) -> BastiaoDetalhe:
        bastiao, _ = self._get_active(bastiao_id)
        self._get_turn(bastiao, turno_id).notas = data.notas
        self._session.flush()
        return self._detail(bastiao)

    # Apoio

    def _give_orders(self, context: Contexto, number: int, data: TurnoNovo) -> Registros:
        orders = []
        for order in data.ordens:
            item = self._get_facility(context.bastiao, order.instalacao_id)
            work = emitir(
                context, number, item, order.opcao, order.valores,
                custo_pc=order.custo_pc, dias=order.dias,
            )  # fmt: skip
            orders.append(
                {"instalacao": item.nome, "nome": work.nome, "detalhe": work.detalhe,
                 "dias": work.dias, "custo_pc": work.custo_pc}
            )  # fmt: skip
        return orders

    def _context(self, bastiao: Bastiao, state: Estado) -> Contexto:
        _, sheet = self._personagens.sheet(bastiao.personagem_id)
        return Contexto(
            bastiao=state,
            nivel=sheet.nivel,
            catalogo=self._catalogo,
            itens=self._sorteios.magic_items(),
            dado=self._die,
            novo_id=_id,
            sortear=self._sorteios.draw_titled,
        )

    def _pay(self, bastiao: Bastiao, cost: int, income: int, discount: bool) -> None:
        if discount:
            # O custo sai antes: a renda do turno não paga as ordens dele.
            self._personagens.move_coins(bastiao.personagem_id, cost)
            self._personagens.move_coins(bastiao.personagem_id, income)

    def _store(self, bastiao: Bastiao, state: Estado, delta_pc: int = 0) -> BastiaoDetalhe:
        self._personagens.move_coins(bastiao.personagem_id, delta_pc)
        apply_changes(self._session, bastiao, {"estado": _dump(state)})
        self._session.flush()
        return self._detail(bastiao)

    def _find(self, bastiao_id: str) -> Bastiao:
        bastiao = self._session.get(Bastiao, bastiao_id)
        if bastiao is None:
            raise NotFoundError("Bastião não encontrado.")
        return bastiao

    def _get_active(self, bastiao_id: str) -> tuple[Bastiao, Estado]:
        bastiao = self._find(bastiao_id)
        if bastiao.excluido_em is not None:
            raise ConflictError("Este bastião está na lixeira. Restaure-o antes de alterar.")
        return bastiao, STATE.validate_python(bastiao.estado)

    @staticmethod
    def _get_facility(state: Estado, instalacao_id: str) -> Instalacao:
        item = state.achar(instalacao_id)
        if item is None:
            raise NotFoundError("Instalação não encontrada.")
        return item

    def _get_turn(self, bastiao: Bastiao, turno_id: str) -> BastiaoTurno:
        turn = self._session.get(BastiaoTurno, turno_id)
        if turn is None or turn.bastiao_id != bastiao.id:
            raise NotFoundError("Turno não encontrado.")
        return turn

    def _facility(self, chave: str) -> Registro:
        facility = self._catalogo.abrir(chave, CATEGORY)
        if facility is None:
            raise NotFoundError("Esta instalação especial não está nos livros importados.")
        return facility

    def _turns(self, bastiao: Bastiao) -> Turnos:
        query = (
            select(BastiaoTurno)
            .where(BastiaoTurno.bastiao_id == bastiao.id)
            .order_by(BastiaoTurno.numero)
        )
        return [*self._session.scalars(query)]

    def _summary(self, bastiao: Bastiao) -> dict[str, Any]:
        owner = self._personagens.get(bastiao.personagem_id)
        state = STATE.validate_python(bastiao.estado)
        turns = self._session.scalar(
            select(func.count()).where(BastiaoTurno.bastiao_id == bastiao.id)
        )
        last = self._session.scalar(
            select(BastiaoTurno)
            .where(BastiaoTurno.bastiao_id == bastiao.id)
            .order_by(BastiaoTurno.numero.desc())
            .limit(1)
        )
        return {
            "id": bastiao.id,
            "nome": bastiao.nome,
            "personagem_id": bastiao.personagem_id,
            "personagem": owner.nome,
            "nivel": owner.calculo.nivel,
            "especiais": len(state.especiais()),
            "defensores": len(state.defesa()),
            "turnos": turns or 0,
            "evento_pendente": last is not None and _pending(last),
            "excluido_em": bastiao.excluido_em,
        }

    def _detail(self, bastiao: Bastiao) -> BastiaoDetalhe:
        state = STATE.validate_python(bastiao.estado)
        owner = self._personagens.get(bastiao.personagem_id)
        sheet, turns = owner.calculo, self._turns(bastiao)
        number = len(turns) + 1
        warnings = regras.conferir(state, sheet, self._catalogo)
        absent = _absent_streak(turns)
        if absent >= sheet.nivel:
            warnings.append(
                f"São {absent} turnos seguidos sem ordens do dono. Com {sheet.nivel}, os "
                "contratados abandonam o bastião (p. 352)."
            )
        context = Contexto(
            state, sheet.nivel, self._catalogo, self._sorteios.magic_items(), self._die, _id,
            self._sorteios.draw_titled,
        )  # fmt: skip
        return BastiaoDetalhe(
            **self._summary(bastiao),
            descricao=bastiao.descricao,
            estado=state,
            moedas_pc=dinheiro.total(FichaDados(**owner.ficha.model_dump()).moedas.model_dump()),
            total_de_especiais=regras.total_de_especiais(sheet.nivel),
            avisos=warnings,
            funcoes=[self._functions(context, item, number) for item in state.especiais()],
            disponiveis=self._available(sheet),
            historico=[_turn(turn) for turn in reversed(turns)],
        )

    def _functions(self, context: Contexto, item: Instalacao, number: int) -> Funcao:
        record_ = self._catalogo.abrir(item.chave, CATEGORY)
        setup = regras.PREPARO.get(item.tipo)
        upgrade = regras.AMPLIAR_ESPECIAL.get(item.tipo)
        return Funcao(
            instalacao_id=item.id,
            ref=record_.ref if record_ else None,
            fora_de_uso=item.fora_ate >= number,
            opcoes=[
                OpcaoDeOrdem(
                    id=option.id, nome=option.nome, ordem=option.ordem, nivel=option.nivel,
                    aviso=option.aviso, campos=list(option.abrir_campos(context, item)),
                )
                for option in OPCOES.get(item.tipo, ())
            ],
            preparo=setup and PreparoDaInstalacao(
                rotulo=setup.rotulo, opcoes=list(setup.opcoes),
                quantas=setup.ampliada if item.ampliada else setup.quantas,
            ),
            ampliar_pc=upgrade[0] * PO if upgrade and not item.ampliada else None,
        )  # fmt: skip

    def _available(self, sheet: Calculo) -> Disponiveis:
        found = [
            InstalacaoDisponivel(
                chave=item.chave, nome=item.nome, nivel=item.dados["nivel"],
                espaco=item.dados["espaco"], contratados=regras.contratados(item),
                ordem=item.dados["ordem"], pre_requisito=item.dados["pre_requisito"],
                atende=regras.atende(item, sheet),
                repetivel=item.chave.rsplit(":", 1)[1] in regras.REPETIVEIS, ref=item.ref,
            )
            for item in self._catalogo.listar(CATEGORY)
        ]  # fmt: skip
        return sorted(found, key=lambda item: item.nivel)


def _id() -> str:
    return uuid.uuid4().hex[:12]


def _dump(state: Estado) -> dict[str, Any]:
    return STATE.dump_python(state, mode="json")


def _pending(turn: BastiaoTurno) -> bool:
    return bool(turn.eventos) and turn.eventos[-1]["decisao"] is not None


def _absent_streak(turns: Turnos) -> int:
    count = 0
    for turn in reversed(turns):
        if not turn.ausente:
            break
        count += 1
    return count


def _turn(turn: BastiaoTurno) -> TurnoDetalhe:
    fields = TurnoDetalhe.model_fields
    return TurnoDetalhe(**{field: getattr(turn, field) for field in fields})
