import os
from typing import Optional

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine, Inspector

SQLGLOT_DIALECTS = {
    "postgresql": "postgres",
    "mysql": "mysql",
    "mariadb": "mysql",
    "mssql": "tsql",
    "sqlite": "sqlite",
    "oracle": "oracle",
    "duckdb": "duckdb",
}
class SQLAlchemySource:
    """
    Manages database connectivity and metadata inspection
    using SQLAlchemy.
    """

    def __init__(self, database_url: str):
        if not database_url:
            raise ValueError("Database URL cannot be empty")

        self.engine: Engine = create_engine(
            database_url,
            pool_pre_ping=True,
        )
    @classmethod
    def from_env(cls, variable: str = "DATABASE_URL"):
        """Create a database source using an environment variable."""

        database_url = os.getenv(variable)

        if not database_url:
            raise ValueError(f"Environment variable {variable} is not configured")

        return cls(database_url)

    def get_inspector(self) -> Inspector:
        """Return SQLAlchemy's metadata inspector."""

        return inspect(self.engine)
    @property
    def sqlglot_dialect(self) -> str | None:
        """Return the SQLGlot dialect, or None for generic parsing."""
        return SQLGLOT_DIALECTS.get(self.engine.dialect.name)
    def test_connection(self) -> dict:
        """Verify database connectivity without reading business data."""

        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "connected",
            "dialect": self.engine.dialect.name,
            "database": self.engine.url.database,
            "host": self.engine.url.host,
            "port": self.engine.url.port,
        }

    def get_schema_names(self) -> list[str]:
        """Return available schema names."""

        return self.get_inspector().get_schema_names()

    def close(self) -> None:
        """Release database connections."""

        self.engine.dispose()
