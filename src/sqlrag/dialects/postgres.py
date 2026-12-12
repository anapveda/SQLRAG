
from sqlglot import exp
from sqlrag.dialects.base import SQLDialect


class PostgreSQLDialect(SQLDialect):
    """
    PostgreSQL-specific SQL rendering and identifier resolution.
    """

    @property
    def sqlglot_dialect(self) -> str:
        return "postgres"

    def quote_identifier(self, identifier: str) -> str:
        if not identifier:
            raise ValueError("Identifier cannot be empty")

        return '"' + identifier.replace('"', '""') + '"'

    def render_table_name(self, fqn: str) -> str:
        parts = fqn.split(".")

        if len(parts) == 3:
            database, schema, table = parts

        elif len(parts) == 2:
            schema, table = parts

        else:
            raise ValueError(
                f"Unsupported table FQN: {fqn}"
            )

        return (
            f"{self.quote_identifier(schema)}."
            f"{self.quote_identifier(table)}"
        )

    def resolve_table_parts(self, table: exp.Table) -> dict:
        return {
            "catalog": table.catalog or None,
            "database": None,
            "schema": table.db or None,
            "table": table.name
        }
