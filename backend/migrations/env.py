from alembic import context

from app.models import Base
from app.models.base import UtcDateTime


def render_item(kind, item, _context):
    """Migrações não dependem do código do app, que pode mudar depois delas."""
    return "sa.DateTime()" if kind == "type" and isinstance(item, UtcDateTime) else False


connection = context.config.attributes.get("connection")
if connection is None:
    from app.core.config import get_settings
    from app.core.database import Database

    settings = get_settings()
    settings.create_directories()
    connection = Database(settings.database_path).engine.connect()

context.configure(
    connection=connection,
    target_metadata=Base.metadata,
    # O SQLite só altera colunas recriando a tabela.
    render_as_batch=True,
    render_item=render_item,
)
with context.begin_transaction():
    context.run_migrations()
