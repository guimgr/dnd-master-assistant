import random
import uuid
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidDataError, NotFoundError
from app.models import Perseguicao
from app.rules_engine import perseguicao as regras
from app.rules_engine.perseguicao import AcaoInvalida, Corredor
from app.rules_engine.perseguicao import Perseguicao as Estado
from app.schemas.estrada import (
    CorredorAgora,
    CorredorEditar,
    CorredorNovo,
    CriarNaCampanha,
    PerseguicaoDetalhe,
    PerseguicaoEditar,
    ResumoDeEstrada,
    TentarFuga,
    TurnoDePerseguicao,
)
from app.services.estrada import EstradaStore
from app.services.personagens import PersonagemService

UNDO_LIMIT = 30
FASES = {"turnos": "Em andamento", "fuga": "Em andamento", "encerrada": "Encerrada"}


class PerseguicaoService:
    def __init__(
        self,
        session: Session,
        personagens: PersonagemService,
        dado: Callable[[int], int] | None = None,
    ) -> None:
        self._store = EstradaStore(session, Perseguicao, Estado, "perseguição")
        self._personagens = personagens
        self._die = dado or (lambda lados: random.SystemRandom().randint(1, lados))

    def list(self, *, excluidos: bool = False) -> list[ResumoDeEstrada]:
        return [
            self._store.summary(item, _status(self._store.load(item)), campanha)
            for item, campanha in self._store.list(excluidos=excluidos)
        ]

    def open(self, perseguicao_id: str) -> PerseguicaoDetalhe:
        return self._detail(self._store.find(perseguicao_id))

    def create(self, data: CriarNaCampanha) -> PerseguicaoDetalhe:
        return self._detail(self._store.create(data))

    def update(self, perseguicao_id: str, data: PerseguicaoEditar) -> PerseguicaoDetalhe:
        item = self._store.get_active(perseguicao_id)
        sent = data.model_dump(exclude_unset=True)
        self._store.rename(item, sent)
        state = self._store.load(item)
        if ambiente := sent.get("ambiente"):
            state.ambiente = ambiente
        self._store.save(item, state)
        return self._detail(item)

    def delete(self, perseguicao_id: str) -> PerseguicaoDetalhe:
        return self._detail(self._store.delete(perseguicao_id))

    def restore(self, perseguicao_id: str) -> PerseguicaoDetalhe:
        return self._detail(self._store.restore(perseguicao_id))

    # Participantes

    def join(self, perseguicao_id: str, data: CorredorNovo) -> PerseguicaoDetalhe:
        """Também vale no meio da perseguição: quem chega joga a Iniciativa (p. 90)."""

        def run(state: Estado) -> None:
            if data.personagem_id:
                runner, bonus = self._from_sheet(state, data)
            elif data.nome:
                bonus = data.bonus_iniciativa
                runner = Corredor(
                    _id(), data.nome, data.lado, 0, data.deslocamento, data.posicao,
                    dict(data.salvaguardas), data.furtividade, data.percepcao_passiva,
                    data.constituicao,
                )  # fmt: skip
            else:
                raise InvalidDataError("Diga o nome de quem participa.")
            rolled = data.iniciativa
            runner.iniciativa = self._die(20) + bonus if rolled is None else rolled
            state.corredores.append(runner)
            state.registro.append(f"{runner.nome} entra com Iniciativa {runner.iniciativa}.")

        return self._change(perseguicao_id, run)

    def edit_runner(
        self, perseguicao_id: str, corredor_id: str, data: CorredorEditar
    ) -> PerseguicaoDetalhe:
        def run(state: Estado) -> None:
            runner = _pick(state, corredor_id)
            if data.posicao is not None:
                runner.posicao = data.posicao
            if data.situacao and data.situacao != runner.situacao:
                regras.mudar_situacao(state, runner, data.situacao)

        return self._change(perseguicao_id, run)

    def remove_runner(self, perseguicao_id: str, corredor_id: str) -> PerseguicaoDetalhe:
        return self._change(
            perseguicao_id, lambda state: regras.retirar(state, _pick(state, corredor_id))
        )

    # Rodada

    def turn(self, perseguicao_id: str, data: TurnoDePerseguicao) -> PerseguicaoDetalhe:
        def run(state: Estado) -> None:
            for side, label in ((regras.PRESA, "uma presa"), (regras.PERSEGUIDOR, "alguém atrás")):
                if not regras.ativos(state, side):
                    raise ConflictError(f"A perseguição precisa de {label} (Mestre, p. 89).")
            regras.jogar_turno(state, regras.Turno(**data.model_dump()), self._die)

        return self._change(perseguicao_id, run)

    def escape(self, perseguicao_id: str, data: TentarFuga) -> PerseguicaoDetalhe:
        attempts = [regras.Fuga(**item.model_dump()) for item in data.fugas]
        return self._change(
            perseguicao_id, lambda state: regras.tentar_fuga(state, attempts, self._die)
        )

    def undo(self, perseguicao_id: str) -> PerseguicaoDetalhe:
        item = self._store.get_active(perseguicao_id)
        if not item.anteriores:
            raise ConflictError("Não há o que desfazer.")
        *rest, last = item.anteriores
        item.estado, item.anteriores = last, rest
        self._store.save(item, self._store.load(item))
        return self._detail(item)

    # Apoio

    def _change(self, perseguicao_id: str, action: Callable[[Estado], object]):
        item = self._store.get_active(perseguicao_id)
        state = self._store.load(item)
        before = item.estado
        try:
            action(state)
        except AcaoInvalida as error:
            raise ConflictError(str(error)) from error
        self._store.save(item, state)
        if item.estado != before:
            item.anteriores = [*item.anteriores, before][-UNDO_LIMIT:]
        return self._detail(item)

    def _from_sheet(self, state: Estado, data: CorredorNovo) -> tuple[Corredor, int]:
        if any(item.personagem_id == data.personagem_id for item in state.corredores):
            raise ConflictError("Este personagem já está na perseguição.")
        personagem, sheet = self._personagens.sheet(data.personagem_id)
        abilities = {item.nome: item for item in sheet.atributos}
        stealth = next(item for item in sheet.pericias if item.nome == "Furtividade")
        exhaustion = int(personagem.estado.get("exaustao", 0))
        runner = Corredor(
            id=_id(),
            nome=personagem.nome,
            lado=data.lado,
            iniciativa=0,
            deslocamento=sheet.deslocamento.valor,
            posicao=data.posicao,
            salvaguardas={nome: int(a.salvaguarda.valor) for nome, a in abilities.items()},
            furtividade=int(stealth.total.valor),
            percepcao_passiva=int(sheet.percepcao_passiva.valor),
            constituicao=abilities["Constituição"].modificador,
            personagem_id=personagem.id,
            exaustao_inicial=exhaustion,
        )
        return runner, int(sheet.iniciativa.valor) - 2 * exhaustion

    def _detail(self, item: Perseguicao) -> PerseguicaoDetalhe:
        state = self._store.load(item)
        active, leader = regras.da_vez(state), regras.lider(state)
        chasers = regras.ativos(state, regras.PERSEGUIDOR)
        return PerseguicaoDetalhe(
            **dict(self._store.summary(item, _status(state))),
            estado=state,
            ordem=[_now(state, runner) for runner in regras.ordem(state)],
            da_vez=active and active.id,
            lider=leader and leader.id,
            percepcao_do_grupo=max((c.percepcao_passiva for c in chasers), default=None),
            pode_desfazer=bool(item.anteriores),
        )


def _now(state: Estado, runner: Corredor) -> CorredorAgora:
    nearest = regras.mais_proximo(state, runner) if runner.situacao == "ativo" else None
    pending = runner.complicacao
    return CorredorAgora(
        id=runner.id,
        metros=runner.metros,
        corridas_livres=max(0, runner.corridas_livres - runner.corridas),
        alvo=nearest and nearest[0].nome,
        distancia=nearest and round(nearest[1], 1),
        complicacao=regras.COMPLICACOES[state.ambiente][pending] if pending else None,
    )


def _status(state: Estado) -> str:
    return "Em preparo" if not state.registro else FASES[state.fase]


def _pick(state: Estado, corredor_id: str) -> Corredor:
    found = next((item for item in state.corredores if item.id == corredor_id), None)
    if found is None:
        raise NotFoundError("Participante não encontrado.")
    return found


def _id() -> str:
    return uuid.uuid4().hex[:12]
