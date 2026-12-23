from datetime import datetime
from typing import Literal

from pydantic import BaseModel

MotivoBackup = Literal["manual", "automatico", "migracao", "restauracao"]


class Situacao(BaseModel):
    aplicativo: Literal["dnd-master-assistant"] = "dnd-master-assistant"
    versao: str
    revisao_banco: str | None
    pasta_dados: str


class Backup(BaseModel):
    nome: str
    motivo: MotivoBackup
    criado_em: datetime
    tamanho_bytes: int


class BackupRestaurado(BaseModel):
    restaurado: str
    backup_anterior: str
