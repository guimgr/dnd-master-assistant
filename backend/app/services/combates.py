import re
import uuid
from dataclasses import asdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Campanha, Combate, CombateEvento
from app.models.base import utc_now
from app.rules_engine import batalha as motor
from app.rules_engine.batalha import Batalha, Combatente
from app.rules_engine.catalogo import Catalogo
from app.rules_engine.encontro import Dificuldade, avaliar
from app.rules_engine.tatica import lembretes
from app.rules_engine.tipos import Ataque, Calculo, Estado
from app.schemas.combate import (
    Adicionar,
    CombateCriar,
    CombateDetalhe,
    CombateEditar,
    CombateResumo,
    CriaturaDados,
    Editar,
    EventoFeito,
    EventoNovo,
)
from app.services.bestiario import known_defenses
from app.services.criaturas import CriaturaService
from app.services.personagens import PersonagemService

# No personagem, a ficha manda nos outros campos.
EDITAVEIS_NO_PERSONAGEM = {
    "contadores", "imunidades", "lado", "notas", "resistencias", "vulnerabilidades",
}  # fmt: skip
# Apelidos porque o método `list` esconde o tipo dentro da classe.
Combatentes = list[Combatente]
Eventos = list[CombateEvento]
Mudancas = list[dict[str, Any]]
NUMERADO = re.compile(r"^(.+) (\d+)$")


class CombateService:
    def __init__(self, session: Session, catalogo: Catalogo) -> None:
        self._session = session
        self._catalogo = catalogo
        self._personagens = PersonagemService(session, catalogo)
        self._criaturas = CriaturaService(session, catalogo)

    # Combates

    def list(self, *, excluidos: bool = False) -> list[CombateResumo]:
        removed = Combate.excluido_em
        rows = self._session.execute(
            select(Combate, Campanha.nome)
            .outerjoin(
                Campanha, (Campanha.id == Combate.campanha_id) & Campanha.excluido_em.is_(None)
            )
            .where(removed.is_not(None) if excluidos else removed.is_(None))
            .order_by(Combate.atualizado_em.desc())
        )
        return [CombateResumo(**_summary(combate, campanha)) for combate, campanha in rows]

    def get(self, combate_id: str) -> CombateDetalhe:
        return self._detail(self._find(combate_id))

    def create(self, data: CombateCriar) -> CombateDetalhe:
        self._check_campaign(data.campanha_id)
        combate = Combate(nome=data.nome, campanha_id=data.campanha_id)
        self._session.add(combate)
        self._session.flush()
        return self._detail(combate)

    def update(self, combate_id: str, data: CombateEditar) -> CombateDetalhe:
        combate = self._get_active(combate_id)
        sent = data.model_dump(exclude_unset=True)
        if "campanha_id" in sent:
            self._check_campaign(sent["campanha_id"])
        for field, value in sent.items():
            setattr(combate, field, value)
        self._session.flush()
        return self._detail(combate)

    def delete(self, combate_id: str) -> CombateDetalhe:
        """Move para a lixeira. Nada é apagado do banco."""
        combate = self._get_active(combate_id)
        combate.excluido_em = utc_now()
        self._session.flush()
        return self._detail(combate)

    def restore(self, combate_id: str) -> CombateDetalhe:
        combate = self._find(combate_id)
        if combate.excluido_em is None:
            raise ConflictError("Este combate não está na lixeira.")
        combate.excluido_em = None
        self._session.flush()
        return self._detail(combate)

    # Eventos

    def act(self, combate_id: str, event: EventoNovo) -> CombateDetalhe:
        combate = self._get_active(combate_id)
        events = self._events(combate)
        before = self._catch_up(combate, events)
        data = event.model_dump(mode="json", exclude={"tipo"})
        if isinstance(event, Adicionar):
            data = {"combatentes": [asdict(item) for item in self._recruit(before, event)]}
        elif isinstance(event, Editar):
            data["campos"] = self._allowed(before, event)
        elif event.tipo == "efeito":
            data["efeito"]["id"] = _new_id()
        try:
            after, _ = motor.aplicar(before, event.tipo, data)
        except motor.EventoInvalido as error:
            raise ConflictError(str(error)) from error
        self._append(combate, events, event.tipo, data)
        return self._finish(combate, before, after)

    def undo(self, combate_id: str) -> CombateDetalhe:
        combate = self._get_active(combate_id)
        events = self._events(combate)
        before = self._catch_up(combate, events, numbers=False)
        active = [item for item in events if item.situacao == "ativo"]
        if all(_only_numbers(item) for item in active):
            raise ConflictError("Não há nada para desfazer.")
        while active:
            last = active.pop()
            last.situacao = "desfeito"
            if not _only_numbers(last):
                break
        return self._finish(combate, before, _replay(active)[0])

    def redo(self, combate_id: str) -> CombateDetalhe:
        combate = self._get_active(combate_id)
        events = self._events(combate)
        before = self._catch_up(combate, events, numbers=False)
        undone = [item for item in events if item.situacao == "desfeito"]
        if not undone:
            raise ConflictError("Não há nada para refazer.")
        undone[0].situacao = "ativo"
        for item in undone[1:]:
            if not _only_numbers(item):
                break
            item.situacao = "ativo"
        after = _replay([item for item in events if item.situacao == "ativo"])[0]
        return self._finish(combate, before, after)

    def _append(self, combate: Combate, events: Eventos, tipo: str, data: dict[str, Any]) -> None:
        for item in events:
            if item.situacao == "desfeito":
                item.situacao = "descartado"
        event = CombateEvento(
            combate_id=combate.id,
            sequencia=events[-1].sequencia + 1 if events else 1,
            tipo=tipo,
            dados=data,
            situacao="ativo",
        )
        self._session.add(event)
        events.append(event)

    def _finish(self, combate: Combate, before: Batalha, after: Batalha) -> CombateDetalhe:
        self._write_sheets(before, after)
        combate.situacao, combate.rodada = after.situacao, after.rodada
        combate.atualizado_em = utc_now()
        self._session.flush()
        return self._detail(combate)

    # Fichas

    def _sheet_changes(self, batalha: Batalha) -> Mudancas:
        """O que mudou nas fichas desde o último evento. Depois do fim, o combate não acompanha."""
        if batalha.situacao == "encerrado":
            return []
        changes = []
        for item in batalha.combatentes:
            found = self._personagens.play(item.personagem_id) if item.personagem_id else None
            if found is None:
                continue
            fields = self._sheet_fields(*found)
            current = asdict(item)
            conditions = found[1].condicoes
            different = {name for name, value in fields.items() if current[name] != value}
            played = bool(different & set(motor.CAMPOS_DO_ESTADO)) or (
                set(_conditions(item)) != set(conditions)
            )
            if different or played:
                changes.append(
                    {
                        "id": item.id,
                        "campos": fields,
                        "condicoes": {key: self._catalogo.nome(key) for key in conditions},
                        "so_numeros": not played,
                    }
                )
        return changes

    def _catch_up(self, combate: Combate, events: Eventos, *, numbers: bool = True) -> Batalha:
        """Traz as fichas para o combate antes de qualquer mudança.

        Desfazer e refazer passam `numbers=False`: CA e PV máximo novos não podem apagar a fila.
        """
        batalha = _replay([item for item in events if item.situacao == "ativo"])[0]
        for change in self._sheet_changes(batalha):
            if change["so_numeros"] and not numbers:
                continue
            batalha, _ = motor.aplicar(batalha, "ficha", change)
            self._append(combate, events, "ficha", change)
        return batalha

    def _write_sheets(self, before: Batalha, after: Batalha) -> None:
        old = {item.id: _shared(item) for item in before.combatentes if item.personagem_id}
        for item in after.combatentes:
            if item.id in old and item.personagem_id and _shared(item) != old[item.id]:
                self._personagens.store_play(item.personagem_id, _shared(item))

    def _sheet_fields(self, nome: str, state: Estado, sheet: Calculo) -> dict[str, Any]:
        return {
            "nome": nome,
            "nivel": sheet.nivel,
            "pv_maximo": int(sheet.pontos_vida.valor),
            "classe_armadura": int(sheet.classe_armadura.valor),
            "bonus_iniciativa": int(sheet.iniciativa.valor),
            "deslocamento": f"{sheet.deslocamento.valor:g} m".replace(".", ","),
            "acoes": [_attack(item) for item in sheet.ataques],
            **{field: getattr(state, field) for field in motor.CAMPOS_DO_ESTADO},
        }

    # Participantes

    def _recruit(self, batalha: Batalha, event: Adicionar) -> Combatentes:
        new = [self._character(batalha, id) for id in dict.fromkeys(event.personagens)]
        names = [item.nome for item in batalha.combatentes] + [item.nome for item in new]
        groups = [
            (self._criaturas.open(item.chave).dados, item.chave, item.quantidade, item.lado, None)
            for item in event.criaturas
        ] + [(item.dados, None, item.quantidade, item.lado, item.nivel) for item in event.avulsos]
        for data, chave, amount, side, level in groups:
            for name in _number(data.nome, amount, names):
                names.append(name)
                new.append(_creature(data, name, chave, side, level))
        if not new:
            raise ConflictError("Escolha quem vai entrar no combate.")
        if len(batalha.combatentes) + len(new) > 100:
            raise ConflictError("Um combate aceita até 100 participantes.")
        return new

    def _character(self, batalha: Batalha, personagem_id: str) -> Combatente:
        found = self._personagens.play(personagem_id)
        if found is None:
            raise NotFoundError("Personagem não encontrado.")
        nome, state, sheet = found
        if any(item.personagem_id == personagem_id for item in batalha.combatentes):
            raise ConflictError(f"{nome} já está neste combate.")
        if sheet.pontos_vida.valor < 1:
            raise ConflictError(f"Escolha a classe de {nome} antes de levar ao combate.")
        conditions = [
            {"id": f"ficha-{key}", "nome": self._catalogo.nome(key), "chave": key}
            for key in state.condicoes
        ]
        return motor.combatente(
            {
                "id": _new_id(),
                "lado": "grupo",
                "personagem_id": personagem_id,
                "especie": personagem_id,
                "efeitos": conditions,
                "resistencias": known_defenses(sheet.resistencias),
                **self._sheet_fields(*found),
            }
        )

    def _allowed(self, batalha: Batalha, event: Editar) -> dict[str, Any]:
        sent = event.campos.model_dump(mode="json", exclude_unset=True)
        found = next((item for item in batalha.combatentes if item.id == event.id), None)
        if found and found.personagem_id and (sent.keys() - EDITAVEIS_NO_PERSONAGEM):
            raise ConflictError(f"Mude isso na ficha de {found.nome}.")
        return sent

    # Apoio

    def _find(self, combate_id: str) -> Combate:
        combate = self._session.get(Combate, combate_id)
        if combate is None:
            raise NotFoundError("Combate não encontrado.")
        return combate

    def _get_active(self, combate_id: str) -> Combate:
        combate = self._find(combate_id)
        if combate.excluido_em is not None:
            raise ConflictError("Este combate está na lixeira. Restaure-o antes de alterar.")
        return combate

    def _check_campaign(self, campanha_id: str | None) -> None:
        if campanha_id is None:
            return
        campanha = self._session.get(Campanha, campanha_id)
        if campanha is None or campanha.excluido_em is not None:
            raise NotFoundError("Campanha não encontrada.")

    def _events(self, combate: Combate) -> Eventos:
        return list(
            self._session.scalars(
                select(CombateEvento)
                .where(CombateEvento.combate_id == combate.id)
                .order_by(CombateEvento.sequencia)
            )
        )

    def _detail(self, combate: Combate) -> CombateDetalhe:
        events = self._events(combate)
        active = [item for item in events if item.situacao == "ativo"]
        batalha, done = _replay(active)
        history = [
            EventoFeito(
                sequencia=item.sequencia, tipo=item.tipo, linhas=what.linhas,
                criado_em=item.criado_em,
            )
            for item, what in zip(active, done, strict=True)
            if what.linhas
        ]  # fmt: skip
        if combate.excluido_em is None:
            # Mostra a ficha como está agora. O evento só é gravado na próxima mudança.
            for change in self._sheet_changes(batalha):
                batalha, _ = motor.aplicar(batalha, "ficha", change)
        campanha = self._session.get(Campanha, combate.campanha_id or "")
        return CombateDetalhe(
            **_summary(combate, campanha.nome if campanha and not campanha.excluido_em else None),
            batalha=batalha,
            dificuldade=_difficulty(batalha),
            historico=history,
            avisos=done[-1].avisos if done else [],
            lembretes={
                item.id: found
                for item in batalha.combatentes
                if (found := lembretes(batalha, item.id))
            },
            pode_desfazer=not all(_only_numbers(item) for item in active),
            pode_refazer=any(item.situacao == "desfeito" for item in events),
        )


def _replay(events: list[CombateEvento]) -> tuple[Batalha, list[motor.Acontecido]]:
    return motor.refazer((item.tipo, item.dados) for item in events)


def _only_numbers(event: CombateEvento) -> bool:
    return event.tipo == "ficha" and event.dados["so_numeros"]


def _summary(combate: Combate, campanha: str | None) -> dict[str, Any]:
    fields = (
        "id", "nome", "campanha_id", "situacao", "rodada", "criado_em", "atualizado_em",
        "excluido_em",
    )  # fmt: skip
    return {field: getattr(combate, field) for field in fields} | {"campanha": campanha}


def _difficulty(batalha: Batalha) -> Dificuldade:
    party = [item.nivel for item in batalha.combatentes if item.lado == "grupo" and item.nivel]
    enemies = [
        (item.nivel_desafio, item.xp) for item in batalha.combatentes if item.lado == "inimigos"
    ]
    return avaliar(party, enemies)


def _conditions(item: Combatente) -> list[str]:
    return [effect.chave for effect in item.efeitos if effect.chave]


def _shared(item: Combatente) -> dict[str, Any]:
    fields = {field: getattr(item, field) for field in motor.CAMPOS_DO_ESTADO}
    return fields | {"condicoes": _conditions(item)}


def _creature(
    data: CriaturaDados, name: str, chave: str | None, side: str, level: int | None
) -> Combatente:
    fields = data.model_dump(mode="json")
    return motor.combatente(
        fields
        | {
            "id": _new_id(),
            "nome": name,
            "especie": f"{chave or ''}|{data.nome}|{side}",
            "chave": chave,
            "lado": side,
            "nivel": level,
            "pv_atual": data.pv_maximo,
            # Um personagem sem ficha não morre ao chegar a 0 PV.
            "cai_inconsciente": level is not None,
        }
    )


def _number(name: str, amount: int, taken: list[str]) -> list[str]:
    """Numera quem tem o mesmo nome, continuando de onde a contagem parou."""
    same = [
        int(found[2]) if (found := NUMERADO.match(item)) and found[1] == name else 1
        for item in taken
        if item == name or ((found := NUMERADO.match(item)) and found[1] == name)
    ]
    if amount == 1 and not same:
        return [name]
    first = max(same, default=0) + 1
    return [f"{name[:110]} {number}" for number in range(first, first + amount)]


def _attack(attack: Ataque) -> dict[str, str]:
    bonus = int(attack.bonus_dano.valor)
    damage = f"{attack.dano}{bonus:+d}" if bonus else attack.dano
    notes = [*attack.propriedades, *([f"Maestria: {attack.maestria}"] if attack.maestria else [])]
    text = (
        f"{int(attack.bonus.valor):+d} para acertar, {attack.alcance}. {damage} {attack.tipo_dano}."
    )
    return {
        "nome": attack.nome,
        "texto": f"{text} {', '.join(notes)}".strip(),
        "secao": "Ataques",
    }


def _new_id() -> str:
    return uuid.uuid4().hex[:12]
