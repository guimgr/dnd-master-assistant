from typing import Any

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidDataError, NotFoundError
from app.models import Campanha, Entidade, Personagem, Relacao, Sessao
from app.models.base import utc_now
from app.rules_engine import lealdade, renome
from app.schemas.entidade import (
    CAMPOS,
    CampoVisivel,
    EntidadeCriar,
    EntidadeDetalhe,
    EntidadeEditar,
    EntidadeResumo,
    EntidadeVisivel,
    MudarLealdade,
    Ponta,
    RelacaoCriar,
    RelacaoDetalhe,
    RelacaoEditar,
    RelacaoVisivel,
    RenomeDe,
    RenomeVisivel,
    SessaoVisivel,
    Tipo,
    VisaoJogadores,
)
from app.services.calendarios import CalendarioService
from app.services.personagens import PersonagemService
from app.services.registro import active_campaign, apply_changes, record

GRUPO = "grupo"
# Dentro da classe, `list` é o método.
Relacoes = list[RelacaoDetalhe]


class EntidadeService:
    """O que existe em uma campanha e como as coisas se ligam."""

    def __init__(self, session: Session, personagens: PersonagemService) -> None:
        self._session = session
        self._personagens = personagens

    def list(
        self, *, campanha_id: str | None, tipo: Tipo | None, excluidas: bool = False
    ) -> list[EntidadeResumo]:
        removed = Entidade.excluido_em
        query = (
            select(Entidade, Campanha.nome)
            .join(Campanha, Campanha.id == Entidade.campanha_id)
            .where(
                Campanha.excluido_em.is_(None),
                removed.is_not(None) if excluidas else removed.is_(None),
            )
            .order_by(Entidade.nome)
        )
        if campanha_id:
            query = query.where(Entidade.campanha_id == campanha_id)
        if tipo:
            query = query.where(Entidade.tipo == tipo)
        return [_summary(item, campanha) for item, campanha in self._session.execute(query)]

    def open(self, entidade_id: str) -> EntidadeDetalhe:
        return self._detail(self._find(entidade_id))

    def create(self, data: EntidadeCriar) -> EntidadeDetalhe:
        active_campaign(self._session, data.campanha_id)
        entidade = Entidade(**data.model_dump(), dados={}, renome={})
        self._session.add(entidade)
        self._session.flush()
        record(self._session, entidade, "criar", {}, data.model_dump())
        return self._detail(entidade)

    def update(self, entidade_id: str, data: EntidadeEditar) -> EntidadeDetalhe:
        entidade = self._get_active(entidade_id)
        sent = data.model_dump(exclude_unset=True)
        if "dados" in sent:
            _check_fields(entidade.tipo, sent["dados"])
            sent["dados"] = {k: v for k, v in (entidade.dados | sent["dados"]).items() if v}
        if "renome" in sent:
            self._check_renown(entidade, sent["renome"])
            merged = entidade.renome | sent["renome"]
            sent["renome"] = {k: v for k, v in merged.items() if v is not None}
        apply_changes(self._session, entidade, sent)
        return self._detail(entidade)

    def delete(self, entidade_id: str) -> EntidadeDetalhe:
        """Move para a lixeira. As relações ficam guardadas e voltam com ela."""
        entidade = self._get_active(entidade_id)
        entidade.excluido_em = utc_now()
        record(self._session, entidade, "excluir", {}, {})
        self._session.flush()
        return self._detail(entidade)

    def restore(self, entidade_id: str) -> EntidadeDetalhe:
        entidade = self._find(entidade_id)
        if entidade.excluido_em is None:
            raise ConflictError("Isto não está na lixeira.")
        entidade.excluido_em = None
        record(self._session, entidade, "restaurar", {}, {})
        self._session.flush()
        return self._detail(entidade)

    def change_loyalty(self, entidade_id: str, data: MudarLealdade) -> EntidadeDetalhe:
        entidade = self._get_active(entidade_id)
        if entidade.tipo != "pnj":
            raise InvalidDataError("Só PNJs têm lealdade.")
        limit = self._loyalty_limit(entidade.campanha_id)
        if data.acao == "parar":
            value = None
        elif data.acao == "comecar":
            if not limit:
                raise InvalidDataError("Coloque os personagens na campanha: o Carisma define isso.")
            value = lealdade.inicial(limit)
        elif entidade.lealdade is None:
            raise ConflictError("A lealdade deste PNJ não está sendo acompanhada.")
        else:
            value = lealdade.avaliar(entidade.lealdade + data.valor, limit).valor
        apply_changes(self._session, entidade, {"lealdade": value})
        return self._detail(entidade)

    # Relações

    def relate(self, data: RelacaoCriar) -> EntidadeDetalhe:
        origem = self._get_active(data.origem_id)
        if data.destino_id:
            campanha_id = self._get_active(data.destino_id).campanha_id
        else:
            personagem = self._session.get(Personagem, data.personagem_id)
            if personagem is None or personagem.excluido_em is not None:
                raise NotFoundError("Personagem não encontrado.")
            campanha_id = personagem.campanha_id
        if campanha_id != origem.campanha_id:
            raise InvalidDataError("Só é possível ligar o que está na mesma campanha.")
        relacao = Relacao(campanha_id=origem.campanha_id, **data.model_dump())
        self._session.add(relacao)
        self._session.flush()
        record(self._session, relacao, "criar", {}, data.model_dump())
        return self._detail(origem)

    def update_relation(self, relacao_id: str, data: RelacaoEditar) -> RelacaoDetalhe:
        relacao = self._find_relation(relacao_id)
        apply_changes(self._session, relacao, data.model_dump(exclude_unset=True))
        found = (item for item in self._relations(relacao.campanha_id) if item.id == relacao_id)
        if (detail := next(found, None)) is None:
            raise ConflictError("Um dos lados desta relação está na lixeira.")
        return detail

    def unrelate(self, relacao_id: str) -> None:
        relacao = self._find_relation(relacao_id)
        fields = ("origem_id", "destino_id", "personagem_id", "tipo", "descricao", "visibilidade")
        record(self._session, relacao, "excluir", {f: getattr(relacao, f) for f in fields}, {})
        self._session.execute(delete(Relacao).where(Relacao.id == relacao_id))

    # Visão dos jogadores

    def for_players(self, campanha_id: str) -> VisaoJogadores:
        campanha = active_campaign(self._session, campanha_id)
        rows = self._session.execute(
            select(Entidade.id, Entidade.tipo, Entidade.nome, Entidade.resumo, Entidade.dados,
                   Entidade.renome)
            .where(
                Entidade.campanha_id == campanha_id,
                Entidade.excluido_em.is_(None),
                Entidade.visibilidade == GRUPO,
            )
            .order_by(Entidade.nome)
        ).all()  # fmt: skip
        names = self._character_names(campanha_id)
        sessions = self._session.execute(
            select(Sessao.numero, Sessao.titulo, Sessao.data, Sessao.resumo)
            .where(
                Sessao.campanha_id == campanha_id,
                Sessao.excluido_em.is_(None),
                Sessao.visibilidade == GRUPO,
            )
            .order_by(Sessao.numero.desc())
        )
        return VisaoJogadores(
            nome=campanha.nome,
            cenario=campanha.cenario,
            descricao=campanha.descricao,
            entidades=[
                EntidadeVisivel(
                    id=row.id, tipo=row.tipo, nome=row.nome, resumo=row.resumo,
                    campos=[
                        CampoVisivel(rotulo=campo.rotulo, texto=row.dados[campo.chave])
                        for campo in CAMPOS[row.tipo]
                        if campo.publico and row.dados.get(campo.chave)
                    ],
                    renome=[
                        RenomeVisivel(nome=names[key], valor=value)
                        for key, value in row.renome.items()
                        if key in names
                    ],
                )
                for row in rows
            ],
            relacoes=[
                RelacaoVisivel(origem=item.origem, tipo=item.tipo, destino=item.destino)
                for item in self._relations(campanha_id, only_visible=True)
            ],
            sessoes=[SessaoVisivel(**row._mapping) for row in sessions],
            calendario=CalendarioService(self._session).for_players(campanha_id),
        )  # fmt: skip

    # Apoio

    def _find(self, entidade_id: str) -> Entidade:
        entidade = self._session.get(Entidade, entidade_id)
        if entidade is None:
            raise NotFoundError("Não encontrado.")
        return entidade

    def _get_active(self, entidade_id: str) -> Entidade:
        entidade = self._find(entidade_id)
        if entidade.excluido_em is not None:
            raise ConflictError("Isto está na lixeira. Restaure antes de alterar.")
        active_campaign(self._session, entidade.campanha_id)
        return entidade

    def _find_relation(self, relacao_id: str) -> Relacao:
        relacao = self._session.get(Relacao, relacao_id)
        if relacao is None:
            raise NotFoundError("Relação não encontrada.")
        return relacao

    def _character_names(self, campanha_id: str) -> dict[str, str]:
        """Quem pode ter renome: o grupo e os personagens da campanha."""
        rows = self._session.execute(
            select(Personagem.id, Personagem.nome)
            .where(Personagem.campanha_id == campanha_id, Personagem.excluido_em.is_(None))
            .order_by(Personagem.nome)
        )
        return {GRUPO: "Grupo", **{row.id: row.nome for row in rows}}

    def _loyalty_limit(self, campanha_id: str) -> int:
        ids = [key for key in self._character_names(campanha_id) if key != GRUPO]
        sheets = [self._personagens.get(key).calculo for key in ids]
        return lealdade.maximo(
            [
                int(item.valor.valor)
                for sheet in sheets
                for item in sheet.atributos
                if item.nome == "Carisma"
            ]
        )

    def _check_renown(self, entidade: Entidade, sent: dict[str, int | None]) -> None:
        if entidade.tipo != "faccao":
            raise InvalidDataError("Só facções têm renome.")
        names = self._character_names(entidade.campanha_id)
        if any(value is not None and key not in names for key, value in sent.items()):
            raise InvalidDataError("Este personagem não está na campanha.")

    def _relations(
        self, campanha_id: str, entidade_id: str | None = None, *, only_visible: bool = False
    ) -> Relacoes:
        """As relações em que os dois lados existem e não estão na lixeira."""
        entities = select(Entidade.id, Entidade.tipo, Entidade.nome).where(
            Entidade.campanha_id == campanha_id, Entidade.excluido_em.is_(None)
        )
        query = select(Relacao).where(Relacao.campanha_id == campanha_id)
        if only_visible:
            entities = entities.where(Entidade.visibilidade == GRUPO)
            query = query.where(Relacao.visibilidade == GRUPO)
        if entidade_id:
            query = query.where(
                or_(Relacao.origem_id == entidade_id, Relacao.destino_id == entidade_id)
            )
        ends = {
            row.id: Ponta(id=row.id, tipo=row.tipo, nome=row.nome)
            for row in self._session.execute(entities)
        }
        characters = select(Personagem.id, Personagem.nome).where(Personagem.excluido_em.is_(None))
        for row in self._session.execute(characters):
            ends[row.id] = Ponta(id=row.id, tipo="personagem", nome=row.nome)
        return [
            RelacaoDetalhe(
                id=item.id, origem=ends[item.origem_id], tipo=item.tipo, destino=ends[target],
                descricao=item.descricao, visibilidade=item.visibilidade,
            )
            for item in self._session.scalars(query.order_by(Relacao.criado_em))
            if item.origem_id in ends and (target := item.destino_id or item.personagem_id) in ends
        ]  # fmt: skip

    def _detail(self, entidade: Entidade) -> EntidadeDetalhe:
        campanha = self._session.get(Campanha, entidade.campanha_id)
        names = self._character_names(campanha.id) if entidade.renome else {}
        return EntidadeDetalhe(
            **_summary(entidade, campanha.nome).model_dump(),
            relacoes=self._relations(campanha.id, entidade.id),
            renome=[
                RenomeDe(chave=key, nome=name, renome=renome.avaliar(entidade.renome[key]))
                for key, name in names.items()
                if key in entidade.renome
            ],
            lealdade=None
            if entidade.lealdade is None
            else lealdade.avaliar(entidade.lealdade, self._loyalty_limit(campanha.id)),
        )


def _summary(entidade: Entidade, campanha: str) -> EntidadeResumo:
    fields = {name: getattr(entidade, name) for name in EntidadeResumo.model_fields.keys()
              - {"campanha"}}  # fmt: skip
    return EntidadeResumo(campanha=campanha, **fields)


def _check_fields(tipo: Tipo, sent: dict[str, Any]) -> None:
    fields = {campo.chave: campo for campo in CAMPOS[tipo]}
    for key, value in sent.items():
        if key not in fields:
            raise InvalidDataError(f"O campo “{key}” não existe neste tipo.")
        if value and fields[key].opcoes and value not in fields[key].opcoes:
            raise InvalidDataError(f"Escolha uma das opções de {fields[key].rotulo}.")
