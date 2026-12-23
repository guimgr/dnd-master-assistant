from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DND_", env_file=ROOT / ".env", extra="ignore")

    data_dir: Path = ROOT / "data"
    port: int = 8765
    log_level: str = "INFO"
    ollama_url: str = "http://127.0.0.1:11434"
    # Horas entre os backups automáticos. Zero desliga.
    backup_hours: int = 24
    frontend_dist: Path = ROOT / "frontend" / "dist"

    @property
    def database_path(self) -> Path:
        return self._data_root / "database" / "campanhas.db"

    @property
    def knowledge_path(self) -> Path:
        return self._data_root / "database" / "conhecimento.db"

    @property
    def books_dir(self) -> Path:
        return self._data_root / "livros"

    @property
    def pages_dir(self) -> Path:
        """Imagens das páginas, geradas pela importação."""
        return self._data_root / "paginas"

    @property
    def backup_dir(self) -> Path:
        return self._data_root / "backups"

    @property
    def ai_settings_path(self) -> Path:
        return self._data_root / "assistente.json"

    @property
    def log_dir(self) -> Path:
        return self._data_root / "logs"

    @property
    def _data_root(self) -> Path:
        # Um caminho relativo vale a partir da raiz do projeto, e não da pasta atual.
        return self.data_dir if self.data_dir.is_absolute() else ROOT / self.data_dir

    def create_directories(self) -> None:
        for path in (self.database_path.parent, self.books_dir, self.backup_dir, self.log_dir):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
