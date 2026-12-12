
from sqlglot import exp
from sqlrag.dialects.base import SQLDialect


class SnowflakeDialect(SQLDialect):
    """
    Snowflake-specific SQL rendering and identifier resolution.
    """

    @property
    def sqlglot_dialect(self) -> str:
        return "snowflake"

    def quote_identifier(self, identifier: str) -> str:
        if not identifier:
            raise ValueError("Identifier cannot be empty")

        return '"' + identifier.replace('"', '""') + '"'

    def render_table_name(self, fqn: str) -> str:
        parts = fqn.split(".")

        if len(parts) != 3 or any(not part for part in parts):
            raise ValueError(
                f"Expected database.schema.table, got: {fqn}"
            )

        database, schema, table = parts

        return ".".join(
            self.quote_identifier(part)
            for part in (database, schema, table)
        )

    def resolve_table_parts(self, table: exp.Table) -> dict:
        return {
            "catalog": table.catalog or None,
            "database": table.catalog or None,
            "schema": table.db or None,
            "table": table.name
        }
