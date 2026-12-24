from pathlib import Path
import re

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


database_url = settings.database_url
if database_url.startswith("sqlite"):
    database_path = database_url.removeprefix("sqlite:///")
    if database_path and not database_path.startswith(":"):
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class CompatibilityResult:
    def __init__(self, result):
        self._result = result

    def fetchall(self):
        return self._result.mappings().all()

    def fetchone(self):
        return self._result.mappings().first()

    @property
    def rowcount(self):
        return self._result.rowcount


class CompatibilityConnection:
    def __init__(self):
        self.connection = engine.connect()
        self.transaction = self.connection.begin()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.transaction.commit()
        else:
            self.transaction.rollback()
        self.connection.close()

    def execute(self, statement: str, params=None):
        sql = statement
        bindings = {}

        if isinstance(params, (tuple, list)):
            if len(params) == 1 and isinstance(params[0], dict):
                bindings = params[0]
            else:
                for index, value in enumerate(params):
                    bindings[f"_p{index}"] = value
                    sql = sql.replace("?", f":_p{index}", 1)
        elif isinstance(params, dict):
            bindings = params

        if sql.upper().startswith("INSERT OR REPLACE"):
            table_match = re.search(r"INSERT OR REPLACE INTO\s+([A-Za-z_][\w]*)", sql, re.I)
            if table_match and table_match.group(1) == "project_members":
                self.connection.execute(
                    text(
                        "DELETE FROM project_members "
                        "WHERE project_id = :_p0 AND user_id = :_p1"
                    ),
                    bindings,
                )
            sql = re.sub(r"^INSERT OR REPLACE", "INSERT", sql, flags=re.I)
        if sql.upper().startswith("INSERT OR IGNORE"):
            sql = re.sub(r"^INSERT OR IGNORE", "INSERT", sql, flags=re.I)
            if database_url.startswith("sqlite"):
                sql += " ON CONFLICT DO NOTHING"

        result = self.connection.execute(text(sql), bindings)
        from app.core.audit import audit_sql_mutation

        audit_sql_mutation(self.connection, statement)
        return CompatibilityResult(result)


def get_connection() -> CompatibilityConnection:
    return CompatibilityConnection()


def init_database() -> None:
    if settings.environment.lower() == "production":
        return
    from alembic import command
    from alembic.config import Config

    backend_root = Path(__file__).resolve().parents[2]
    migration_config = Config(str(backend_root / "alembic.ini"))
    migration_config.set_main_option("script_location", str(backend_root / "alembic"))
    migration_config.set_main_option("prepend_sys_path", str(backend_root))
    command.upgrade(migration_config, "head")
