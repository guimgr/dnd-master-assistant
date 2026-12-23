import asyncio
import logging
import mimetypes
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import __version__
from app.ai.acervo import AcervoLoader
from app.ai.ollama import Ollama
from app.api import (
    armadilhas,
    assistente,
    bastioes,
    biblioteca,
    calendarios,
    campanhas,
    combates,
    criaturas,
    entidades,
    itens_magicos,
    perseguicoes,
    personagens,
    sessoes,
    sistema,
    sorteios,
    viagens,
)
from app.core.config import Settings, get_settings
from app.core.database import Database
from app.core.errors import AppError
from app.core.knowledge import KnowledgeDatabase
from app.core.logging import configure_logging
from app.services.assistente import ConfiguracaoStore
from app.services.backups import BackupService
from app.services.catalogo import CatalogoLoader
from app.services.sorteios import TabelaLoader

logger = logging.getLogger(__name__)

# No Windows, o registro pode associar .js a texto simples, e o navegador recusaria a interface.
mimetypes.add_type("text/javascript", ".js")

LOCAL_HOSTS = ["127.0.0.1", "localhost"]
BACKUP_CHECK_SECONDS = 3600
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        settings.create_directories()
        configure_logging(settings.log_dir, settings.log_level)
        app.state.settings = settings
        app.state.knowledge = KnowledgeDatabase(settings.knowledge_path)
        app.state.catalogo = CatalogoLoader(app.state.knowledge)
        app.state.tabelas = TabelaLoader(app.state.knowledge)
        app.state.acervo = AcervoLoader(app.state.knowledge)
        app.state.fornecedor = Ollama(settings.ollama_url)
        app.state.configuracao_ia = ConfiguracaoStore(settings.ai_settings_path)
        app.state.database = Database(settings.database_path)
        app.state.backups = BackupService(app.state.database, settings.backup_dir)
        app.state.backups.migrate()
        logger.info("Aplicativo %s iniciado", __version__)
        keeper = asyncio.create_task(_keep_backups(app.state.backups, settings.backup_hours))
        yield
        keeper.cancel()
        with suppress(asyncio.CancelledError):
            await keeper
        app.state.knowledge.close()
        app.state.database.close()

    app = FastAPI(
        title="D&D 5.5e Master Assistant",
        version=__version__,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )

    @app.middleware("http")
    async def reject_foreign_origin(request: Request, call_next):
        # Impede que outro site aberto no navegador altere dados locais.
        origin = request.headers.get("origin")
        if (
            origin
            and request.method not in SAFE_METHODS
            and urlsplit(origin).hostname not in LOCAL_HOSTS
        ):
            return JSONResponse({"detail": "Origem não permitida."}, status_code=403)
        return await call_next(request)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, error: AppError):
        return JSONResponse({"detail": error.message}, status_code=error.status_code)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, error: Exception):
        logger.error("Erro em %s %s", request.method, request.url.path, exc_info=error)
        return JSONResponse(
            {"detail": "Erro inesperado. Os detalhes estão no arquivo de log."}, status_code=500
        )

    app.include_router(armadilhas.router, prefix="/api")
    app.include_router(assistente.router, prefix="/api")
    app.include_router(bastioes.router, prefix="/api")
    app.include_router(biblioteca.router, prefix="/api")
    app.include_router(calendarios.router, prefix="/api")
    app.include_router(campanhas.router, prefix="/api")
    app.include_router(combates.router, prefix="/api")
    app.include_router(criaturas.router, prefix="/api")
    app.include_router(entidades.router, prefix="/api")
    app.include_router(itens_magicos.router, prefix="/api")
    app.include_router(perseguicoes.router, prefix="/api")
    app.include_router(personagens.router, prefix="/api")
    app.include_router(sessoes.router, prefix="/api")
    app.include_router(sistema.router, prefix="/api")
    app.include_router(sorteios.router, prefix="/api")
    app.include_router(viagens.router, prefix="/api")
    _serve_frontend(app, settings.frontend_dist)
    return app


async def _keep_backups(backups: BackupService, hours: int) -> None:
    """Confere ao abrir e de hora em hora. Uma falha não derruba o aplicativo."""
    while hours > 0:
        try:
            await asyncio.to_thread(backups.create_if_due, timedelta(hours=hours))
        except Exception:
            logger.exception("O backup automático falhou")
        await asyncio.sleep(BACKUP_CHECK_SECONDS)


def _serve_frontend(app: FastAPI, dist: Path) -> None:
    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        root = dist.resolve()
        index = root / "index.html"
        if path == "api" or path.startswith("api/"):
            return JSONResponse({"detail": "Endereço não encontrado."}, status_code=404)
        if not index.is_file():
            return JSONResponse(
                {"detail": "A interface não foi compilada. Execute instalar.bat outra vez."}, status_code=503
            )
        requested = (root / path).resolve()
        if path and requested.is_file() and requested.is_relative_to(root):
            return FileResponse(requested)
        if path.startswith("assets/"):
            return JSONResponse({"detail": "Arquivo não encontrado."}, status_code=404)
        # As demais rotas pertencem ao React Router. Sem cache, para não prender versão antiga.
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
