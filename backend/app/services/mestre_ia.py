from collections.abc import Iterator

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.mestre import (
    SPEECH,
    SUMMARY,
    clean_speech,
    not_in_notes,
    speech_request,
    split_notes,
    summary_request,
)
from app.core.errors import AppError, ConflictError
from app.models import Entidade
from app.schemas.assistente import (
    EventoErro,
    EventoFim,
    EventoIA,
    EventoTexto,
    Fala,
    PedidoResumo,
)
from app.schemas.entidade import CAMPOS, EntidadeDetalhe
from app.services.assistente import AssistenteService
from app.services.entidades import EntidadeService

SPEECH_TOKENS = 250
SUMMARY_TOKENS = 600
# Um pouco de liberdade na voz; no resumo, nenhuma.
VOICE = 0.4
PLAIN = 0.0
KNOWN_PEOPLE = 10
# Somados, cabem com folga no menor contexto.
FIELD = 400
DRIVES = {"motivacao", "objetivos", "medos"}
# "historico" entra pelo fim, que é o mais recente. "segredo" só com licença do mestre.
OUT_OF_SPEECH = {"estatisticas", "segredo", "historico"} | DRIVES


class MestreIAService:
    """Ajuda da IA durante o jogo. Nada do que ela escreve é gravado aqui."""

    def __init__(
        self,
        session: Session,
        assistente: AssistenteService,
        entidades: EntidadeService,
    ) -> None:
        self._session = session
        self._assistente = assistente
        self._entidades = entidades

    # PNJ

    def speak(self, data: Fala) -> Iterator[EventoIA]:
        """O que é só do mestre não vai para o modelo, a menos que ele permita."""
        npc = self._entidades.open(data.pnj_id)
        if npc.tipo != "pnj" or npc.excluido_em is not None:
            raise ConflictError("Escolha um PNJ da campanha.")
        talk = [
            ("Grupo" if item.quem == "grupo" else npc.nome, item.texto[:FIELD])
            for item in data.conversa
        ]
        message = speech_request(
            npc.nome,
            self._known_by(npc, data.segredos),
            [
                f"{item.rotulo}: {npc.dados[item.chave][:FIELD]}"
                for item in CAMPOS["pnj"]
                if item.chave in DRIVES and npc.dados.get(item.chave)
            ],
            [*talk, ("Grupo", data.fala)],
        )
        answer, model = self._assistente.write(SPEECH, message, SPEECH_TOKENS, VOICE)
        return _finish(answer, model, lambda text: (clean_speech(text, npc.nome), []))

    def _known_by(self, npc: EntidadeDetalhe, secrets: bool) -> list[str]:
        facts = [f"Resumo: {npc.resumo[:FIELD]}"] if npc.resumo else []
        for field in CAMPOS["pnj"]:
            text = npc.dados.get(field.chave)
            if text and (
                field.chave not in OUT_OF_SPEECH or (secrets and field.chave == "segredo")
            ):
                facts.append(f"{field.rotulo}: {text[:FIELD]}")
        if history := npc.dados.get("historico"):
            facts.append(f"O que já viveu com o grupo: {history[-FIELD:]}")
        linked = set()
        for relation in npc.relacoes:
            if relation.visibilidade != "grupo" and not secrets:
                continue
            linked |= {relation.origem.id, relation.destino.id}
            text = f"{relation.origem.nome} {relation.tipo} {relation.destino.nome}"
            # A descrição da relação é sempre do mestre.
            facts.append(
                f"{text}: {relation.descricao[:FIELD]}" if secrets and relation.descricao else text
            )
        rows = self._session.scalars(
            select(Entidade)
            .where(
                Entidade.campanha_id == npc.campanha_id,
                Entidade.tipo != "regra",
                Entidade.id != npc.id,
                Entidade.visibilidade == "grupo",
                Entidade.excluido_em.is_(None),
            )
            .order_by(Entidade.atualizado_em.desc())
        ).all()
        # Quem tem relação com o PNJ vem primeiro.
        rows = sorted(rows, key=lambda row: row.id not in linked)[:KNOWN_PEOPLE]
        facts += [f"De conhecimento geral: {row.nome}. {row.resumo[:160]}".strip() for row in rows]
        return facts

    # Sessão

    def summarize(self, data: PedidoResumo) -> Iterator[EventoIA]:
        """Anotação longa é resumida em partes, para caber no contexto de um PC simples."""
        parts = split_notes(data.texto)
        writers = [
            self._assistente.write(SUMMARY, summary_request(part), SUMMARY_TOKENS, PLAIN)
            for part in parts
        ]

        def joined() -> Iterator[str]:
            for number, (answer, _) in enumerate(writers):
                if number:
                    yield "\n\n"
                yield from answer

        def review(text: str) -> tuple[str, list[str]]:
            text = text.replace("*", "").strip()
            strange = not_in_notes(text, data.texto)
            if not strange:
                return text, []
            return text, [f"Confira, porque não está nas anotações: {', '.join(strange[:8])}."]

        return _finish(joined(), writers[0][1], review)


def _finish(answer, model: str, review) -> Iterator[EventoIA]:
    parts: list[str] = []
    try:
        for part in answer:
            parts.append(part)
            yield EventoTexto(texto=part)
    except AppError as error:
        yield EventoErro(detalhe=error.message)
        return
    text, notices = review("".join(parts))
    yield EventoFim(situacao="respondida", texto=text, avisos=notices, modelo=model)
