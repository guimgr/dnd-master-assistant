from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.rules_engine.catalogo import Catalogo
from app.services.backups import BackupService
from app.services.biblioteca import BibliotecaService
from app.services.campanhas import CampanhaService
from app.services.combates import CombateService
from app.services.criaturas import CriaturaService
from app.services.entidades import EntidadeService
from app.services.personagens import PersonagemService
from app.services.sessoes import SessaoService


def get_session(request: Request) -> Iterator[Session]:
    yield from request.app.state.database.session()


def get_campanhas(session: Annotated[Session, Depends(get_session, scope="function")]):
    return CampanhaService(session)


def get_entidades(session: Annotated[Session, Depends(get_session, scope="function")]):
    return EntidadeService(session)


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


Criaturas = Annotated[CriaturaService, Depends(get_criaturas)]
Combates = Annotated[CombateService, Depends(get_combates)]
Entidades = Annotated[EntidadeService, Depends(get_entidades)]
Sessoes = Annotated[SessaoService, Depends(get_sessoes)]
Personagens = Annotated[PersonagemService, Depends(get_personagens)]
BibliotecaDep = Annotated[BibliotecaService, Depends(get_biblioteca)]
Campanhas = Annotated[CampanhaService, Depends(get_campanhas)]
Backups = Annotated[BackupService, Depends(get_backups)]
