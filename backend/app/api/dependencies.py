from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.ai.computador import read_computer
from app.rules_engine.catalogo import Catalogo
from app.services.armadilhas import ArmadilhaService
from app.services.assistente import AssistenteService
from app.services.backups import BackupService
from app.services.bastioes import BastiaoService
from app.services.biblioteca import BibliotecaService
from app.services.calendarios import CalendarioService
from app.services.campanhas import CampanhaService
from app.services.combates import CombateService
from app.services.criaturas import CriaturaService
from app.services.entidades import EntidadeService
from app.services.itens_proprios import ItemProprioService
from app.services.mestre_ia import MestreIAService
from app.services.perseguicoes import PerseguicaoService
from app.services.personagens import PersonagemService
from app.services.sessoes import SessaoService
from app.services.sorteios import SorteioService
from app.services.viagens import ViagemService


def get_session(request: Request) -> Iterator[Session]:
    yield from request.app.state.database.session()


def get_campanhas(session: Annotated[Session, Depends(get_session, scope="function")]):
    return CampanhaService(session)


def get_sessoes(session: Annotated[Session, Depends(get_session, scope="function")]):
    return SessaoService(session)


def get_backups(request: Request) -> BackupService:
    return request.app.state.backups


def get_biblioteca(
    request: Request, session: Annotated[Session, Depends(get_session, scope="function")]
) -> BibliotecaService:
    settings = request.app.state.settings
    return BibliotecaService(
        session, request.app.state.knowledge, settings.books_dir, settings.pages_dir
    )


def get_assistente(
    request: Request, session: Annotated[Session, Depends(get_session, scope="function")]
) -> AssistenteService:
    state = request.app.state
    return AssistenteService(
        session, state.acervo, state.fornecedor, state.configuracao_ia, read_computer()
    )


def get_catalogo(
    request: Request, session: Annotated[Session, Depends(get_session, scope="function")]
) -> Catalogo:
    return request.app.state.catalogo.load(session)


CatalogoDep = Annotated[Catalogo, Depends(get_catalogo)]


def get_personagens(
    session: Annotated[Session, Depends(get_session, scope="function")], catalogo: CatalogoDep
) -> PersonagemService:
    return PersonagemService(session, catalogo)


def get_criaturas(
    session: Annotated[Session, Depends(get_session, scope="function")], catalogo: CatalogoDep
) -> CriaturaService:
    return CriaturaService(session, catalogo)


def get_combates(
    session: Annotated[Session, Depends(get_session, scope="function")], catalogo: CatalogoDep
) -> CombateService:
    return CombateService(session, catalogo)


def get_entidades(
    session: Annotated[Session, Depends(get_session, scope="function")],
    personagens: Annotated[PersonagemService, Depends(get_personagens)],
) -> EntidadeService:
    return EntidadeService(session, personagens)


def get_sorteios(request: Request, catalogo: CatalogoDep) -> SorteioService:
    return SorteioService(request.app.state.tabelas.load(), catalogo)


def get_bastioes(
    session: Annotated[Session, Depends(get_session, scope="function")],
    catalogo: CatalogoDep,
    personagens: Annotated[PersonagemService, Depends(get_personagens)],
    sorteios: Annotated[SorteioService, Depends(get_sorteios)],
) -> BastiaoService:
    return BastiaoService(session, catalogo, personagens, sorteios)


def get_itens_proprios(
    session: Annotated[Session, Depends(get_session, scope="function")],
    catalogo: CatalogoDep,
    personagens: Annotated[PersonagemService, Depends(get_personagens)],
) -> ItemProprioService:
    return ItemProprioService(session, catalogo, personagens)


def get_calendarios(
    session: Annotated[Session, Depends(get_session, scope="function")],
) -> CalendarioService:
    return CalendarioService(session)


def get_viagens(
    session: Annotated[Session, Depends(get_session, scope="function")],
    personagens: Annotated[PersonagemService, Depends(get_personagens)],
) -> ViagemService:
    return ViagemService(session, personagens)


def get_perseguicoes(
    session: Annotated[Session, Depends(get_session, scope="function")],
    personagens: Annotated[PersonagemService, Depends(get_personagens)],
) -> PerseguicaoService:
    return PerseguicaoService(session, personagens)


def get_armadilhas(
    session: Annotated[Session, Depends(get_session, scope="function")], catalogo: CatalogoDep
) -> ArmadilhaService:
    return ArmadilhaService(session, catalogo)


def get_mestre_ia(
    session: Annotated[Session, Depends(get_session, scope="function")],
    assistente: Annotated[AssistenteService, Depends(get_assistente)],
    entidades: Annotated[EntidadeService, Depends(get_entidades)],
) -> MestreIAService:
    return MestreIAService(session, assistente, entidades)


MestreIA = Annotated[MestreIAService, Depends(get_mestre_ia)]
Armadilhas = Annotated[ArmadilhaService, Depends(get_armadilhas)]
Calendarios = Annotated[CalendarioService, Depends(get_calendarios)]
Viagens = Annotated[ViagemService, Depends(get_viagens)]
Perseguicoes = Annotated[PerseguicaoService, Depends(get_perseguicoes)]
Bastioes = Annotated[BastiaoService, Depends(get_bastioes)]
ItensProprios = Annotated[ItemProprioService, Depends(get_itens_proprios)]
Criaturas = Annotated[CriaturaService, Depends(get_criaturas)]
Combates = Annotated[CombateService, Depends(get_combates)]
Entidades = Annotated[EntidadeService, Depends(get_entidades)]
Sorteios = Annotated[SorteioService, Depends(get_sorteios)]
Sessoes = Annotated[SessaoService, Depends(get_sessoes)]
Personagens = Annotated[PersonagemService, Depends(get_personagens)]
AssistenteDep = Annotated[AssistenteService, Depends(get_assistente)]
BibliotecaDep = Annotated[BibliotecaService, Depends(get_biblioteca)]
Campanhas = Annotated[CampanhaService, Depends(get_campanhas)]
Backups = Annotated[BackupService, Depends(get_backups)]
