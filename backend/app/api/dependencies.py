from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.services.backups import BackupService
from app.services.biblioteca import BibliotecaService
from app.services.campanhas import CampanhaService


def get_session(request: Request) -> Iterator[Session]:
    yield from request.app.state.database.session()


def get_campanhas(session: Annotated[Session, Depends(get_session, scope="function")]):
    return CampanhaService(session)


def get_backups(request: Request) -> BackupService:
    return request.app.state.backups


def get_biblioteca(
    request: Request, session: Annotated[Session, Depends(get_session, scope="function")]
) -> BibliotecaService:
    settings = request.app.state.settings
    return BibliotecaService(
        session, request.app.state.knowledge, settings.books_dir, settings.pages_dir
    )


BibliotecaDep = Annotated[BibliotecaService, Depends(get_biblioteca)]
Campanhas = Annotated[CampanhaService, Depends(get_campanhas)]
Backups = Annotated[BackupService, Depends(get_backups)]
