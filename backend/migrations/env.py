from alembic import context

from app.config import get_settings
from app.database import Database
from app.models import Base
from app.models.base import UTCDateTime


def render_item(type_, obj, autogen_context):
    """Write our timestamp type as plain text, so migrations do not import application code."""
    return "sa.Text()" if type_ == "type" and isinstance(obj, UTCDateTime) else False


def run(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,
        render_item=render_item,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline migrations are not supported; run against the database file.")

# The application passes its own connection; the command line opens the configured database.
existing = context.config.attributes.get("connection")
if existing is not None:
    run(existing)
else:
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    database = Database(settings.database_path)
    with database.engine.begin() as connection:
        run(connection)
    database.dispose()
