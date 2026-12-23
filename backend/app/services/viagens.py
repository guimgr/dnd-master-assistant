import random
import uuid
from collections.abc import Callable
from dataclasses import asdict, replace

from sqlalchemy.orm import Session

from app.core.errors import AppError, ConflictError, InvalidDataError, NotFoundError
from app.models import Viagem
from app.rules_engine import viagem as regras
from app.rules_engine.sorteio import jogar
from app.rules_engine.viagem import Estagio, Viajante
from app.rules_engine.viagem import Viagem as Estado
from app.schemas.estrada import (
    CriarNaCampanha,
    EstagioEditar,
    ResumoDeEstrada,
    TerrenoDeViagem,
    TesteDeViagem,
    ViagemDetalhe,
    ViagemEditar,
    ViajanteNovo,
)
from app.services.estrada import EstradaStore
from app.services.personagens import PersonagemService

Viajantes = list[Viajante]


class ViagemService:
    def __init__(
        self,
        session: Session,
        personagens: PersonagemService,
        dado: Callable[[int], int] | None = None,
    ) -> None:
        self._store = EstradaStore(session, Viagem, Estado, "viagem")
        self._personagens = personagens
        self._die = dado or (lambda lados: random.SystemRandom().randint(1, lados))

    def list(self, *, excluidos: bool = False) -> list[ResumoDeEstrada]:
        return [
            self._store.summary(item, _progress(self._store.load(item)), campanha)
            for item, campanha in self._store.list(excluidos=excluidos)
        ]

    def open(self, viagem_id: str) -> ViagemDetalhe:
        return self._detail(self._store.find(viagem_id))

    def create(self, data: CriarNaCampanha) -> ViagemDetalhe:
        state = Estado(estagios=[Estagio(_id())])
        return self._detail(self._store.create(data, state))

    def update(self, viagem_id: str, data: ViagemEditar) -> ViagemDetalhe:
        item = self._store.get_active(viagem_id)
        sent = data.model_dump(exclude_unset=True)
        self._store.rename(item, sent)
        state = self._store.load(item)
        _assign(state, sent)
        self._store.save(item, state)
        return self._detail(item)

    def delete(self, viagem_id: str) -> ViagemDetalhe:
        return self._detail(self._store.delete(viagem_id))

    def restore(self, viagem_id: str) -> ViagemDetalhe:
        return self._detail(self._store.restore(viagem_id))

    # Viajantes

    def add_traveler(self, viagem_id: str, data: ViajanteNovo) -> ViagemDetalhe:
        item = self._store.get_active(viagem_id)
        state = self._store.load(item)
        if data.personagem_id:
            if any(v.personagem_id == data.personagem_id for v in state.viajantes):
                raise ConflictError("Este personagem já está na viagem.")
            traveler = self._from_sheet(
                Viajante(_id(), "", personagem_id=data.personagem_id), strict=True
            )
        elif data.nome:
            traveler = Viajante(_id(), **data.model_dump())
        else:
            raise InvalidDataError("Diga o nome de quem viaja.")
        state.viajantes.append(traveler)
        self._store.save(item, state)
        return self._detail(item)

    def remove_traveler(self, viagem_id: str, viajante_id: str) -> ViagemDetalhe:
        item = self._store.get_active(viagem_id)
        state = self._store.load(item)
        state.viajantes.remove(_pick(state.viajantes, viajante_id, "Viajante"))
        self._store.save(item, state)
        return self._detail(item)

    # Estágios

    def add_stage(self, viagem_id: str) -> ViagemDetalhe:
        """O estágio novo começa onde o último termina, com o mesmo jeito de viajar."""
        item = self._store.get_active(viagem_id)
        state = self._store.load(item)
        stage = Estagio(_id())
        if state.estagios:
            last = state.estagios[-1]
            kept = (
                "terreno", "movimento", "ritmo", "viajante_lento", "deslocamento",
                "ignora_terreno", "km_h", "horas_por_dia",
            )  # fmt: skip
            stage = Estagio(_id(), inicio=last.fim, **{key: getattr(last, key) for key in kept})
        state.estagios.append(stage)
        self._store.save(item, state)
        return self._detail(item)

    def update_stage(
        self, viagem_id: str, estagio_id: str, data: EstagioEditar
    ) -> ViagemDetalhe:
        item = self._store.get_active(viagem_id)
        state = self._store.load(item)
        stage = _pick(state.estagios, estagio_id, "Estágio")
        sent = {key: getattr(data, key) for key in data.model_fields_set}
        _assign(stage, sent)
        self._store.save(item, state)
        return self._detail(item)

    def remove_stage(self, viagem_id: str, estagio_id: str) -> ViagemDetalhe:
        item = self._store.get_active(viagem_id)
        state = self._store.load(item)
        state.estagios.remove(_pick(state.estagios, estagio_id, "Estágio"))
        self._store.save(item, state)
        return self._detail(item)

    def weather(self, viagem_id: str, estagio_id: str) -> ViagemDetalhe:
        return self._run(viagem_id, estagio_id, self._weather)

    def distance(self, viagem_id: str, estagio_id: str) -> ViagemDetalhe:
        return self._run(viagem_id, estagio_id, self._distance)

    def finish(self, viagem_id: str, estagio_id: str) -> ViagemDetalhe:
        def run(state: Estado, stage: Estagio) -> None:
            if not stage.distancia_km:
                raise InvalidDataError("Diga a distância do estágio antes de concluir.")
            state.viajantes = self._live(state)
            regras.concluir(state, stage)

        return self._run(viagem_id, estagio_id, run)

    def test(self, viagem_id: str, estagio_id: str, data: TesteDeViagem) -> ViagemDetalhe:
        def run(state: Estado, stage: Estagio) -> None:
            traveler = _pick(self._live(state), data.viajante_id, "Viajante")
            self._test(state, stage, traveler, data)

        return self._run(viagem_id, estagio_id, run)

    def _weather(self, _state: Estado, stage: Estagio) -> None:
        stage.clima = regras.sortear_clima(self._die)

    def _distance(self, _state: Estado, stage: Estagio) -> None:
        rolled = jogar(regras.TERRENOS[stage.terreno].encontro, self._die)
        stage.registro.append(f"Distância de encontro: {rolled.total} metros (Mestre, p. 38).")

    def _test(
        self, state: Estado, stage: Estagio, traveler: Viajante, data: TesteDeViagem
    ) -> None:
        label, skill, _ = regras.DESAFIOS[data.desafio]
        foraging = data.desafio == "forragear"
        days = regras.andar(stage).dias
        # p. 40: uma vez por estágio, ou por dia se o estágio for menor que um dia.
        if foraging and traveler.id in stage.forragearam:
            raise ConflictError(f"{traveler.nome} já forrageou neste estágio.")
        result = regras.testar(
            stage, data.desafio, getattr(traveler, skill), self._die,
            vantagem=data.vantagem, total=data.total,
        )  # fmt: skip
        rolled = f"d20: {' e '.join(map(str, result.dados))}" if result.dados else "na mesa"
        line = f"{label}, {traveler.nome}: {result.total} ({rolled}) contra CD {result.cd}"
        if foraging:
            stage.forragearam.append(traveler.id)
        if result.sucesso:
            line += ". Sucesso."
            if foraging:
                food, water = regras.achar_suprimentos(traveler.sabedoria, days, self._die)
                state.comida_kg = round(state.comida_kg + food, 2)
                state.agua_l = round(state.agua_l + water, 2)
                line += f" Achou {_number(food)} kg de comida e {_number(water)} L de água."
        else:
            line += ". Falha."
            if data.desafio == "orientar":
                extra = regras.perder_rumo(self._die)
                stage.atraso_pct += extra
                line += f" O grupo se perde: o estágio dura mais {extra}%."
        stage.registro.append(line)

    # Apoio

    def _run(
        self, viagem_id: str, estagio_id: str, action: Callable[[Estado, Estagio], None]
    ) -> ViagemDetalhe:
        item = self._store.get_active(viagem_id)
        state = self._store.load(item)
        stage = _pick(state.estagios, estagio_id, "Estágio")
        if stage.concluido:
            raise ConflictError("Este estágio já foi concluído. Reabra-o antes de mudar.")
        action(state, stage)
        self._store.save(item, state)
        return self._detail(item)

    def _live(self, state: Estado) -> Viajantes:
        return [self._from_sheet(item) for item in state.viajantes]

    def _from_sheet(self, traveler: Viajante, *, strict: bool = False) -> Viajante:
        """Os números da ficha de agora. Personagem na lixeira fica com os últimos."""
        if traveler.personagem_id is None:
            return traveler
        try:
            personagem, sheet = self._personagens.sheet(traveler.personagem_id)
        except AppError:
            if strict:
                raise
            return traveler
        skills = {item.nome: int(item.total.valor) for item in sheet.pericias}
        wisdom = next(item for item in sheet.atributos if item.nome == "Sabedoria")
        penalty = 2 * int(personagem.estado.get("exaustao", 0))
        size = sheet.tamanho if sheet.tamanho in regras.AGUA else traveler.tamanho
        return replace(
            traveler, nome=personagem.nome, tamanho=size, sabedoria=wisdom.modificador,
            sobrevivencia=skills["Sobrevivência"] - penalty,
            percepcao=skills["Percepção"] - penalty,
        )  # fmt: skip

    def _detail(self, item: Viagem) -> ViagemDetalhe:
        state = self._store.load(item)
        travelers = self._live(state)
        food, water = regras.necessidade(travelers)
        return ViagemDetalhe(
            **dict(self._store.summary(item, _progress(state))),
            estado=state,
            viajantes=travelers,
            andamentos=[regras.andar(stage) for stage in state.estagios],
            comida_por_dia=food,
            agua_por_dia=water,
            terrenos=[
                TerrenoDeViagem(nome=nome, **asdict(terreno))
                for nome, terreno in regras.TERRENOS.items()
            ],
            ref_terreno=regras.REF_TERRENO,
        )


def _progress(state: Estado) -> str:
    done = sum(stage.concluido for stage in state.estagios)
    return f"{done} de {len(state.estagios)} estágios concluídos"


def _assign(target: object, sent: dict) -> None:
    for key, value in sent.items():
        # Só o clima pode voltar a ficar vazio.
        if value is not None or key == "clima":
            setattr(target, key, value)


def _pick(items: list, item_id: str, label: str):
    found = next((item for item in items if item.id == item_id), None)
    if found is None:
        raise NotFoundError(f"{label} não encontrado.")
    return found


def _number(value: float) -> str:
    return f"{value:g}".replace(".", ",")


def _id() -> str:
    return uuid.uuid4().hex[:12]
