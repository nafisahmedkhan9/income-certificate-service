"""SQLite engine, sessions and migrations."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR

BUSY_TIMEOUT_MS = 5000


class Database:
    """Owns the engine.

    Reads use deferred transactions. Writes use BEGIN IMMEDIATE, taking the write lock at the
    start, so a transaction cannot read a row and then fail or act on stale data when it writes.
    """

    def __init__(self, path: Path):
        self.path = path
        self.engine = create_engine(f"sqlite:///{path.as_posix()}")
        event.listen(self.engine, "connect", self._on_connect)
        event.listen(self.engine, "begin", self._on_begin)
        self._write_engine = self.engine.execution_options(sqlite_begin="IMMEDIATE")
        self._read_sessions = sessionmaker(self.engine, expire_on_commit=False)
        self._write_sessions = sessionmaker(self._write_engine, expire_on_commit=False)

    @staticmethod
    def _on_connect(dbapi_connection, _record) -> None:
        dbapi_connection.isolation_level = None  # _on_begin issues BEGIN instead of the driver
        cursor = dbapi_connection.cursor()
        cursor.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    @staticmethod
    def _on_begin(connection: Connection) -> None:
        mode = connection.get_execution_options().get("sqlite_begin", "DEFERRED")
        connection.exec_driver_sql(f"BEGIN {mode}")

    @contextmanager
    def read_session(self) -> Iterator[Session]:
        with self._read_sessions() as session:
            yield session

    @contextmanager
    def write_session(self) -> Iterator[Session]:
        """The caller (a service) commits. Anything uncommitted is rolled back."""
        with self._write_sessions() as session:
            yield session

    def upgrade(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._run_alembic(lambda cfg: command.upgrade(cfg, "head"))

    def drop_all(self) -> None:
        self._run_alembic(lambda cfg: command.downgrade(cfg, "base"))

    def _run_alembic(self, action) -> None:
        config = Config()
        config.set_main_option("script_location", (BACKEND_DIR / "migrations").as_posix())
        with self._write_engine.begin() as connection:
            config.attributes["connection"] = connection
            action(config)

    def dispose(self) -> None:
        self.engine.dispose()
