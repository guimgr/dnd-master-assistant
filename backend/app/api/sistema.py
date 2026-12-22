from fastapi import APIRouter, Request, status

from app import __version__
from app.api.dependencies import Backups
from app.schemas.sistema import Backup, BackupRestaurado, Situacao

router = APIRouter(tags=["sistema"])


@router.get("/situacao", response_model=Situacao)
def get_situacao(request: Request):
    database = request.app.state.database
    return Situacao(
        versao=__version__,
        revisao_banco=database.current_revision(),
        pasta_dados=str(database.path.parent.parent),
    )


@router.get("/backups", response_model=list[Backup])
def list_backups(backups: Backups):
    return backups.list()


@router.post("/backups", response_model=Backup, status_code=status.HTTP_201_CREATED)
def create_backup(backups: Backups):
    return backups.create()


@router.post("/backups/{nome}/restaurar", response_model=BackupRestaurado)
def restore_backup(nome: str, backups: Backups):
    return backups.restore(nome)
