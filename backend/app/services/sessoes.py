from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Campanha, Sessao
from app.models.base import utc_now
from app.schemas.sessao import (
    SessaoCriar,
    SessaoDados,
    SessaoDetalhe,
    SessaoEditar,
    SessaoResumo,
)
from app.services.registro import active_campaign, apply_changes, record


class SessaoService:
    """Preparação e acompanhamento das sessões de jogo."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list(self, *, campanha_id: str | None, excluidas: bool = False) -> list[SessaoResumo]:
        removed = Sessao.excluido_em
        query = (
            select(Sessao, Campanha.nome)
            .join(Campanha, Campanha.id == Sessao.campanha_id)
            .where(
                Campanha.excluido_em.is_(None),
                removed.is_not(None) if excluidas else removed.is_(None),
            )
            .order_by(Campanha.nome, Sessao.numero.desc())
        )
        if campanha_id:
            query = query.where(Sessao.campanha_id == campanha_id)
        return [_summary(item, campanha) for item, campanha in self._session.execute(query)]

    def open(self, sessao_id: str) -> SessaoDetalhe:
        return self._detail(self._find(sessao_id))

    def create(self, data: SessaoCriar) -> SessaoDetalhe:
        active_campaign(self._session, data.campanha_id)
        return self._add(data.campanha_id, data.titulo, data.data, SessaoDados())

    def update(self, sessao_id: str, data: SessaoEditar) -> SessaoDetalhe:
        sessao = self._get_active(sessao_id)
        sent = data.model_dump(mode="json", exclude_unset=True)
        parts = {key: sent.pop(key) for key in SessaoDados.model_fields if key in sent}
        # Compara com os campos completos, como ficam gravados.
        full = data.model_dump(mode="json", include=set(parts))
        apply_changes(self._session, sessao, {**sent, "dados": {**sessao.dados, **full}})
        return self._detail(sessao)

    def next(self, sessao_id: str) -> SessaoDetalhe:
        """Cria a sessão seguinte com o que ficou por jogar, revelar ou entregar."""
        sessao = self._get_active(sessao_id)
        dados = SessaoDados(**sessao.dados)
        pending = SessaoDados(
            cenas=[item for item in dados.cenas if not item.feita],
            pistas=[item for item in dados.pistas if not item.feito],
            recompensas=[item for item in dados.recompensas if not item.feito],
        )
        return self._add(sessao.campanha_id, "", "", pending)

    def delete(self, sessao_id: str) -> SessaoDetalhe:
        sessao = self._get_active(sessao_id)
        sessao.excluido_em = utc_now()
        record(self._session, sessao, "excluir", {}, {})
        self._session.flush()
        return self._detail(sessao)

    def restore(self, sessao_id: str) -> SessaoDetalhe:
        sessao = self._find(sessao_id)
        if sessao.excluido_em is None:
            raise ConflictError("Esta sessão não está na lixeira.")
        sessao.excluido_em = None
        record(self._session, sessao, "restaurar", {}, {})
        self._session.flush()
        return self._detail(sessao)

    def _add(self, campanha_id: str, titulo: str, data: str, dados: SessaoDados) -> SessaoDetalhe:
        # Conta também as da lixeira, para o número não se repetir quando uma voltar.
        last = self._session.scalar(
            select(func.max(Sessao.numero)).where(Sessao.campanha_id == campanha_id)
        )
        sessao = Sessao(
            campanha_id=campanha_id,
            numero=(last or 0) + 1,
            titulo=titulo,
            data=data,
            dados=dados.model_dump(mode="json"),
        )
        self._session.add(sessao)
        self._session.flush()
        record(self._session, sessao, "criar", {}, {"titulo": titulo, "dados": sessao.dados})
        return self._detail(sessao)

    def _find(self, sessao_id: str) -> Sessao:
        sessao = self._session.get(Sessao, sessao_id)
        if sessao is None:
            raise NotFoundError("Sessão não encontrada.")
        return sessao

    def _get_active(self, sessao_id: str) -> Sessao:
        sessao = self._find(sessao_id)
        if sessao.excluido_em is not None:
            raise ConflictError("Esta sessão está na lixeira. Restaure-a antes de alterar.")
        active_campaign(self._session, sessao.campanha_id)
        return sessao

    def _detail(self, sessao: Sessao) -> SessaoDetalhe:
        campanha = self._session.get(Campanha, sessao.campanha_id)
        previous = self._session.scalar(
            select(Sessao.resumo)
            .where(
                Sessao.campanha_id == sessao.campanha_id,
                Sessao.numero < sessao.numero,
                Sessao.excluido_em.is_(None),
            )
            .order_by(Sessao.numero.desc())
            .limit(1)
        )
        return SessaoDetalhe(
            **_summary(sessao, campanha.nome).model_dump(),
            dados=SessaoDados(**sessao.dados),
            resumo=sessao.resumo,
            notas_mestre=sessao.notas_mestre,
            anterior=previous or "",
        )


def _summary(sessao: Sessao, campanha: str) -> SessaoResumo:
    fields = SessaoResumo.model_fields.keys() - {"campanha"}
    return SessaoResumo(campanha=campanha, **{name: getattr(sessao, name) for name in fields})
