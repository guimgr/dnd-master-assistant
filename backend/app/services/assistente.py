import json
import re
from collections import defaultdict
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any, get_args

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.acervo import AcervoLoader
from app.ai.computador import Computador
from app.ai.consultor import HOUSE_RULE, INSTRUCTIONS, build_message, check
from app.ai.criador import CREATION, Campo, build_format, build_request, clean
from app.ai.fornecedor import Fornecedor, IndisponivelError, Pedido
from app.ai.lexico import query_weights, stems
from app.ai.perfis import PERFIS, POR_ID, Perfil, recommend
from app.ai.trechos import Trecho
from app.core.errors import AppError, ConflictError
from app.models import Correcao, Entidade, Revisao
from app.schemas.assistente import (
    CampoProposto,
    ComputadorLido,
    ConfiguracaoIA,
    EstadoIA,
    EventoErro,
    EventoFim,
    EventoFontes,
    EventoIA,
    EventoProgresso,
    EventoTexto,
    Fonte,
    PedidoCriacao,
    PerfilLido,
    Pergunta,
    Proposta,
)
from app.schemas.biblioteca import Referencia
from app.schemas.entidade import CAMPOS
from app.schemas.sorteio import Alinhamento
from app.services.busca import normalize
from app.services.registro import active_campaign

# "E o alcance?" continua a pergunta anterior; "Como agarrar um inimigo?" começa outro assunto.
CONTINUES = re.compile(r"(e|mas|entao|nesse caso|nessa|nisso|isso)\b")
HOUSE_RULES = 2
# O que já existe na campanha e vai junto do pedido, do mais recente para o mais antigo.
CAMPAIGN_FACTS = 12
# Campos que dependem do andamento do jogo ou das regras. A IA não os preenche.
NOT_CREATED = {"situacao", "historico", "estatisticas", "data", "niveis"}
CREATION_TOKENS = 1500
CREATIVITY = 0.6
SPECIES = ":registro:phb:especie:"
OFF = "O Ollama não está aberto, por isso só os trechos dos livros aparecem."
MISSING = "O modelo de IA ainda não foi baixado, por isso só os trechos dos livros aparecem."


class ConfiguracaoStore:
    """Escolha de modelo deste computador. Fica fora do banco, que pode ir para outro PC."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self) -> ConfiguracaoIA:
        try:
            return ConfiguracaoIA.model_validate_json(self._path.read_text(encoding="utf-8"))
        except (OSError, ValidationError):
            return ConfiguracaoIA()

    def write(self, data: ConfiguracaoIA) -> None:
        content = json.dumps(data.model_dump(), ensure_ascii=False, indent=2)
        self._path.write_text(content, encoding="utf-8")


class AssistenteService:
    def __init__(
        self,
        session: Session,
        acervo: AcervoLoader,
        fornecedor: Fornecedor,
        configuracao: ConfiguracaoStore,
        computador: Computador,
    ) -> None:
        self._session = session
        self._acervo = acervo
        self._provider = fornecedor
        self._settings = configuracao
        self._computer = computador

    # Configuração

    def state(self) -> EstadoIA:
        try:
            version = self._provider.versao()
            installed = [item.nome for item in self._provider.modelos()]
        except AppError:
            version, installed = None, []
        settings = self._settings.read()
        profile, model = self._current(settings)
        return EstadoIA(
            ollama=version is not None,
            versao=version,
            computador=ComputadorLido(
                memoria_gb=self._computer.memoria_gb,
                video_gb=self._computer.video_gb,
                placa=self._computer.placa,
            ),
            perfis=[
                PerfilLido(
                    id=item.id,
                    nome=item.nome,
                    descricao=item.descricao,
                    modelo=item.modelo,
                    download_gb=item.download_gb,
                    instalado=item.modelo is None or item.modelo in installed,
                )
                for item in PERFIS
            ],
            recomendado=recommend(self._computer),
            configuracao=settings,
            perfil=profile.id,
            modelo=model,
            pronto=model is None or model in installed,
            modelos_instalados=installed,
        )

    def configure(self, data: ConfiguracaoIA) -> EstadoIA:
        _, before = self._current(self._settings.read())
        self._settings.write(data)
        _, after = self._current(data)
        if before is not None and before != after:
            self._unload(before)
        return self.state()

    def unload(self) -> EstadoIA:
        _, model = self._current(self._settings.read())
        if model is not None:
            self._unload(model)
        return self.state()

    def download(self, modelo: str) -> Iterator[EventoIA]:
        try:
            for done, total in self._provider.baixar(modelo):
                yield EventoProgresso(baixado=done, total=total)
        except AppError as error:
            yield EventoErro(detalhe=error.message)
            return
        yield EventoFim(situacao="respondida", modelo=modelo)

    # Consultor de regras

    def ask(self, data: Pergunta) -> Iterator[EventoIA]:
        """Lê o banco antes de responder: a sessão fecha quando a resposta começa a sair."""
        profile, model = self._current(self._settings.read())
        sources = self._sources(data, profile.trechos)
        return self._answer(data, sources, profile, model)

    def _answer(
        self, data: Pergunta, sources: list[Fonte], profile: Perfil, model: str | None
    ) -> Iterator[EventoIA]:
        yield EventoFontes(fontes=sources)
        if not sources:
            yield EventoFim(situacao="nao_encontrada")
            return
        if model is None:
            yield EventoFim(situacao="trechos")
            return
        passages = [(_heading(item), item.texto) for item in sources]
        request = Pedido(
            modelo=model,
            instrucoes=INSTRUCTIONS,
            mensagem=build_message(data.pergunta, passages, data.anterior),
            contexto=profile.contexto,
            maximo=profile.maximo,
        )
        parts: list[str] = []
        try:
            for part in self._provider.gerar(request):
                parts.append(part)
                yield EventoTexto(texto=part)
        except AppError as error:
            if parts:
                yield EventoErro(detalhe=error.message)
                return
            off = isinstance(error, IndisponivelError)
            missing = not off and not self.state().pronto
            notice = OFF if off else MISSING if missing else error.message
            yield EventoFim(situacao="trechos", avisos=[notice])
            return
        checked = check("".join(parts), f"{data.anterior} {data.pergunta}", passages)
        if not checked.encontrada:
            yield EventoFim(situacao="nao_encontrada", modelo=model)
            return
        yield EventoFim(
            situacao="respondida",
            texto=checked.texto,
            citadas=checked.citadas,
            avisos=_warnings(checked.citadas, checked.numeros_sem_fonte),
            modelo=model,
        )

    # Pedidos de outras telas

    def write(
        self, instructions: str, message: str, limit: int, temperature: float
    ) -> tuple[Iterator[str], str]:
        """Texto aos poucos e o modelo que o escreve."""
        request = self._request(instructions, message, limit, temperature)
        return self._provider.gerar(request), request.modelo

    def fill(
        self, instructions: str, message: str, limit: int, temperature: float, shape: dict[str, Any]
    ) -> tuple[dict[str, Any], str]:
        """Resposta no formato pedido e o modelo que a escreveu."""
        request = self._request(instructions, message, limit, temperature)
        return self._provider.gerar_estruturado(request, shape), request.modelo

    def _request(self, instructions: str, message: str, limit: int, temperature: float) -> Pedido:
        profile, model = self._current(self._settings.read())
        if model is None:
            raise ConflictError("Para usar a IA, escolha um perfil com modelo em Configurações.")
        return Pedido(
            modelo=model,
            instrucoes=instructions,
            mensagem=message,
            contexto=profile.contexto,
            maximo=limit,
            temperatura=temperature,
        )

    # Criação

    def create(self, data: PedidoCriacao) -> Proposta:
        fields = [item for item in CAMPOS[data.tipo] if item.chave not in NOT_CREATED]
        message = build_request(data.tipo, data.pedido, self._campaign_facts(data.campanha_id))
        names = {
            item.chave: Campo(
                item.rotulo,
                self._options(item.chave) or item.opcoes,
                item.linhas == 1,
            )
            for item in fields
        }
        filled, model = self.fill(
            CREATION, message, CREATION_TOKENS, CREATIVITY, build_format(names)
        )
        answer = clean(filled, names)
        return Proposta(
            tipo=data.tipo,
            nome=answer.pop("nome")[:120],
            campos=[
                CampoProposto(
                    chave=item.chave,
                    rotulo=item.rotulo,
                    linhas=item.linhas,
                    texto=answer[item.chave],
                )
                for item in fields
            ],
            modelo=model,
        )

    def _options(self, key: str) -> Sequence[str]:
        """Opções dos livros para campos que a pessoa escreve livremente."""
        if key == "alinhamento":
            return get_args(Alinhamento)
        if key == "especie":
            found = {item.titulo for item in self._acervo.load().trechos if SPECIES in item.id}
            return sorted(found)
        return ()

    def _campaign_facts(self, campanha_id: str | None) -> list[str]:
        if campanha_id is None:
            return []
        campaign = active_campaign(self._session, campanha_id)
        rows = self._session.scalars(
            select(Entidade)
            .where(
                Entidade.campanha_id == campanha_id,
                Entidade.tipo != "regra",
                Entidade.excluido_em.is_(None),
            )
            .order_by(Entidade.atualizado_em.desc())
            .limit(CAMPAIGN_FACTS)
        )
        about = ". ".join(filter(None, [campaign.nome, campaign.cenario, campaign.descricao[:600]]))
        return [
            f"Campanha: {about}",
            *(f"{row.nome} ({row.tipo}): {row.resumo[:160]}".rstrip(": ") for row in rows),
        ]

    # Apoio

    def _current(self, settings: ConfiguracaoIA) -> tuple[Perfil, str | None]:
        profile = POR_ID[settings.perfil or recommend(self._computer)]
        if profile.modelo is None:
            return profile, None
        return profile, settings.modelo or profile.modelo

    def _unload(self, model: str) -> None:
        try:
            self._provider.liberar(model)
        except AppError:
            # Se o Ollama está fechado, a memória já está livre.
            return

    def _sources(self, data: Pergunta, limit: int) -> list[Fonte]:
        question = data.pergunta
        if data.anterior and (CONTINUES.match(normalize(question)) or not _subject(question)):
            question = f"{data.anterior} {question}"
        rejected = set(
            self._session.scalars(
                select(Revisao.registro_chave).where(Revisao.decisao == "rejeitado")
            )
        )
        found = [
            item
            for item in self._acervo.load().search(question, limit + len(rejected), data.livro)
            if item.referencia not in rejected
        ][:limit]
        corrections: dict[str, list[Correcao]] = defaultdict(list)
        keys = [item.referencia for item in found if item.tipo == "registro"]
        for row in self._session.scalars(select(Correcao).where(Correcao.registro_chave.in_(keys))):
            corrections[row.registro_chave].append(row)
        house = self._house_rules(data.campanha_id, question, set(keys))
        # A regra da casa vem primeiro, para não ficar de fora quando o contexto é pequeno.
        sources = house + [
            Fonte(
                numero=0,
                tipo=item.tipo,
                referencia_id=item.referencia,
                titulo=item.titulo,
                caminho=item.caminho,
                referencia=Referencia(
                    livro=item.livro, livro_titulo=item.livro_titulo, pagina=item.pagina
                ),
                texto=_corrected(item, corrections[item.referencia]),
            )
            for item in found
        ]
        return [
            item.model_copy(update={"numero": number})
            for number, item in enumerate(sources, start=1)
        ]

    def _house_rules(
        self, campanha_id: str | None, question: str, records: set[str]
    ) -> list[Fonte]:
        if campanha_id is None:
            return []
        campaign = active_campaign(self._session, campanha_id)
        rows = self._session.scalars(
            select(Entidade)
            .where(
                Entidade.campanha_id == campanha_id,
                Entidade.tipo == "regra",
                Entidade.excluido_em.is_(None),
            )
            .order_by(Entidade.nome)
        )
        subject = _subject(question)
        chosen = []
        for rule in rows:
            title = set(stems(rule.nome))
            linked = rule.dados.get("registro") in records
            named = bool(title) and len(title & subject) * 2 >= len(title)
            if rule.dados.get("situacao") == "Valendo" and (linked or named):
                chosen.append(rule)
        return [
            Fonte(
                numero=0,
                tipo="regra",
                referencia_id=rule.id,
                titulo=rule.nome,
                caminho=campaign.nome,
                referencia=None,
                texto=rule.dados.get("texto") or rule.resumo or rule.nome,
            )
            for rule in chosen[:HOUSE_RULES]
        ]


def _subject(question: str) -> set[str]:
    return {word for word, weight in query_weights(question).items() if weight >= 1}


def _corrected(item: Trecho, corrections: list[Correcao]) -> str:
    """O trecho do livro continua inteiro; a correção da pessoa vem anunciada antes dele."""
    notes = [
        f"Correção conferida pela mesa: {row.campo.replace('/', ', ').replace('_', ' ')} "
        f"é {row.valor_corrigido}, e não {row.valor_original}."
        for row in corrections
    ]
    return "\n".join([*notes, item.texto])


def _heading(source: Fonte) -> str:
    if source.referencia is None:
        return f"{HOUSE_RULE}: {source.titulo}"
    path = f"{source.caminho} › " if source.caminho else ""
    return (
        f"{path}{source.titulo} ({source.referencia.livro_titulo}, p. {source.referencia.pagina})"
    )


def _warnings(cited: list[int], numbers: list[str]) -> list[str]:
    warnings = []
    if not cited:
        warnings.append("A resposta não disse de que trecho saiu. Confira os trechos abaixo.")
    if numbers:
        warnings.append(
            f"Confira no livro: {', '.join(numbers)} não aparece nos trechos consultados."
            if len(numbers) == 1
            else f"Confira no livro: {', '.join(numbers)} não aparecem nos trechos consultados."
        )
    return warnings
