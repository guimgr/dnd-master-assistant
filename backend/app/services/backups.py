import logging
import re
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock

from app.core.database import Database, head_revision, is_known_revision
from app.core.errors import AppError, NotFoundError
from app.schemas.sistema import Backup, BackupRestaurado, MotivoBackup

logger = logging.getLogger(__name__)

NAME_PATTERN = re.compile(
    r"campanhas-(\d{8}-\d{6}-\d{6})-(manual|automatico|migracao|restauracao)\.db"
)
TIME_FORMAT = "%Y%m%d-%H%M%S-%f"


class BackupService:
    """Cópias feitas pela API de backup do SQLite, segura com o banco em uso."""

    def __init__(self, database: Database, backup_dir: Path) -> None:
        self._database = database
        self._dir = backup_dir
        self._lock = Lock()

    def list(self) -> list[Backup]:
        backups = [self._describe(path) for path in self._dir.glob("campanhas-*.db")]
        return sorted(
            (item for item in backups if item), key=lambda item: item.criado_em, reverse=True
        )

    def create(self, motivo: MotivoBackup = "manual") -> Backup:
        with self._lock:
            return self._create(motivo)

    def create_if_due(self, interval: timedelta) -> Backup | None:
        """Backup automático: só quando algo mudou e o último já tem o intervalo pedido.

        Nenhum backup antigo é apagado: sem mudança não há cópia nova, e cada uma é pequena.
        """
        with self._lock:
            last = max((item.criado_em for item in self.list()), default=None)
            changed = self._changed_at()
            if changed is None or (
                last and (changed <= last or datetime.now(UTC) - last < interval)
            ):
                return None
            return self._create("automatico")

    def _changed_at(self) -> datetime | None:
        """Última gravação, no banco ou no diário que o SQLite ainda não juntou a ele."""
        path = self._database.path
        files = [path, path.with_name(f"{path.name}-wal")]
        times = [item.stat() for item in files if item.is_file()]
        written = [item.st_mtime for item in times if item.st_size]
        return datetime.fromtimestamp(max(written), UTC) if written else None

    def restore(self, nome: str) -> BackupRestaurado:
        source = self._path(nome)
        with self._lock:
            self._validate(source)
            safety = self._create("restauracao")
            try:
                _copy(source, self._database.path)
                self._database.upgrade()
            except Exception:
                logger.exception("Falha ao restaurar %s; voltando ao estado anterior", nome)
                _copy(self._dir / safety.nome, self._database.path)
                raise
        logger.info("Backup %s restaurado; estado anterior em %s", nome, safety.nome)
        return BackupRestaurado(restaurado=nome, backup_anterior=safety.nome)

    def migrate(self) -> None:
        """Atualiza o banco, com cópia prévia quando já existem dados."""
        current = self._database.current_revision()
        if current is not None and not is_known_revision(current):
            raise AppError("O banco foi criado por uma versão mais nova do aplicativo.")
        if current == head_revision():
            return
        if current is not None:
            self.create("migracao")
        self._database.upgrade()

    def _create(self, motivo: MotivoBackup) -> Backup:
        name = f"campanhas-{datetime.now(UTC).strftime(TIME_FORMAT)}-{motivo}.db"
        target = self._dir / name
        # O nome definitivo só aparece quando a cópia está completa.
        partial = target.with_suffix(".parcial")
        try:
            _copy(self._database.path, partial)
            partial.rename(target)
        finally:
            partial.unlink(missing_ok=True)
        logger.info("Backup criado: %s", name)
        backup = self._describe(target)
        assert backup is not None
        return backup

    def _path(self, nome: str) -> Path:
        # O padrão também impede caminhos fora da pasta de backups.
        path = self._dir / nome
        if not NAME_PATTERN.fullmatch(nome) or not path.is_file():
            raise NotFoundError("Backup não encontrado.")
        return path

    def _describe(self, path: Path) -> Backup | None:
        match = NAME_PATTERN.fullmatch(path.name)
        if match is None:
            return None
        return Backup(
            nome=path.name,
            motivo=match[2],
            criado_em=datetime.strptime(match[1], TIME_FORMAT).replace(tzinfo=UTC),
            tamanho_bytes=path.stat().st_size,
        )

    @staticmethod
    def _validate(path: Path) -> None:
        try:
            with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as source:
                healthy = source.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                revision = source.execute("SELECT version_num FROM alembic_version").fetchone()
        except sqlite3.DatabaseError as error:
            raise AppError("O arquivo de backup está danificado.") from error
        if not healthy or revision is None:
            raise AppError("O arquivo de backup está danificado.")
        if not is_known_revision(revision[0]):
            raise AppError("O backup foi criado por uma versão mais nova do aplicativo.")


def _copy(source: Path, target: Path) -> None:
    with closing(sqlite3.connect(source)) as origin, closing(sqlite3.connect(target)) as copy:
        origin.backup(copy)
