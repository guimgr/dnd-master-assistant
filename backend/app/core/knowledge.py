"""Acesso ao banco dos livros. O aplicativo só lê."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.core.errors import ConflictError
from app.models.conhecimento import SCHEMA_VERSION


class KnowledgeDatabase:
    def __init__(self, path: Path) -> None:
        self.path = path
        # Sem conexões guardadas: a importação pode trocar o arquivo com o aplicativo aberto.
        self._engine = create_engine(
            f"sqlite:///file:{path.as_posix()}?mode=ro&uri=true", poolclass=NullPool
        )

    @property
    def available(self) -> bool:
        if not self.path.is_file():
            return False
        with self._engine.connect() as connection:
            return connection.scalar(text("PRAGMA user_version")) == SCHEMA_VERSION

    @contextmanager
    def session(self) -> Iterator[Session]:
        if not self.available:
            raise ConflictError("Os livros ainda não foram importados nesta versão do aplicativo.")
        with Session(self._engine) as session:
            yield session

    def close(self) -> None:
        self._engine.dispose()
