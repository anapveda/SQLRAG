import logging
import os

import sqlglot
from sqlglot import exp
from sqlalchemy.engine.reflection import ObjectKind

from sqlrag.sources.base import (
    ColumnMeta,
    ForeignKeyMeta,
    IndexMeta,
    ObjectMeta,
)
from sqlrag.sources.sql_source import SQLAlchemySource

# Logs go to stderr by default. This matters later because in an
# MCP server, stdout is reserved for the protocol.
logger = logging.getLogger(__name__)


class SQLAlchemyMetadataSource:
    SYSTEM_SCHEMAS_BY_DIALECT = {
        "postgresql": {"information_schema", "pg_catalog", "pg_toast"},
        "mssql": {"information_schema", "sys"},
        "snowflake": {"information_schema"},
    }

    def __init__(
        self,
        source: SQLAlchemySource,
        schemas: list[str] | None = None,
        database_id: str | None = None,
    ):
        self.source = source
        self.inspector = source.get_inspector()
        self.schemas = schemas
        self.database_id = database_id

    # ------------------------------------------------------------------
    # Helpers: call something, and never let it crash the ingest
    # ------------------------------------------------------------------
    def _safe(self, fn, default, *args, **kwargs):
        """Call fn. If it fails for any reason, log it and return default."""
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            logger.warning(
                "Skipped %s: %s %s",
                getattr(fn, "__name__", "call"),
                type(exc).__name__,
                exc,
            )
            return default

    def _bulk(self, method_name, schema_name, kind):
        """Call an Inspector get_multi_* method for a whole schema."""
        method = getattr(self.inspector, method_name)
        return self._safe(method, {}, schema=schema_name, kind=kind)

    # ------------------------------------------------------------------
    # Schemas and database name
    # ------------------------------------------------------------------
    def _schemas_to_scan(self) -> list[str]:
        if self.schemas is not None:
            return list(self.schemas)

        excluded = self.SYSTEM_SCHEMAS_BY_DIALECT.get(
            self.source.engine.dialect.name, set()
        )
        schema_names = self._safe(self.inspector.get_schema_names, [])

        return [
            schema_name
            for schema_name in schema_names
            if schema_name.casefold() not in excluded
        ]

    def _get_database_name(self) -> str:
        database = self.source.engine.url.database or self.database_id

        if database is None:
            raise ValueError("Database name is missing from the SQLAlchemy URL")

        # SQLite gives a file path like "demo.db" or "C:/data/demo.db".
        # Use just the file name without folders or extension.
        if self.source.engine.dialect.name == "sqlite":
            database = os.path.splitext(os.path.basename(database))[0]

        return database

    # ------------------------------------------------------------------
    # Converters: raw Inspector dicts -> our dataclasses
    # ------------------------------------------------------------------
    def _to_columns(self, raw_columns) -> list[ColumnMeta]:
        return [
            ColumnMeta(
                name=column["name"],
                data_type=str(column["type"]),
                nullable=column.get("nullable", True),
                comment=column.get("comment"),
            )
            for column in raw_columns
        ]

    def _to_foreign_keys(self, raw_fks, schema_name) -> list[ForeignKeyMeta]:
        database = self._get_database_name()

        return [
            ForeignKeyMeta(
                columns=fk.get("constrained_columns") or [],
                ref_fqn=(
                    f"{database}."
                    f"{fk.get('referred_schema') or schema_name}."
                    f"{fk['referred_table']}"
                ),
                ref_columns=fk.get("referred_columns") or [],
                inferred=False,
            )
            for fk in raw_fks
        ]

    def _to_indexes(self, raw_indexes) -> list[IndexMeta]:
        return [
            IndexMeta(
                # Some engines return None as the index name.
                name=index.get("name") or "unnamed",
                # Expression-based indexes can report None as a column.
                columns=[c for c in (index.get("column_names") or []) if c],
                unique=bool(index.get("unique")),
            )
            for index in raw_indexes
        ]

    # ------------------------------------------------------------------
    # Tables (bulk reflection: a few queries per schema)
    # ------------------------------------------------------------------
    def get_tables(self) -> list[ObjectMeta]:
        objects = []
        database = self._get_database_name()

        for schema_name in self._schemas_to_scan():
            columns = self._bulk("get_multi_columns", schema_name, ObjectKind.TABLE)
            comments = self._bulk("get_multi_table_comment", schema_name, ObjectKind.TABLE)
            pks = self._bulk("get_multi_pk_constraint", schema_name, ObjectKind.TABLE)
            fks = self._bulk("get_multi_foreign_keys", schema_name, ObjectKind.TABLE)
            indexes = self._bulk("get_multi_indexes", schema_name, ObjectKind.TABLE)

            # Each key is (schema, table_name)
            for key, raw_columns in sorted(columns.items(), key=lambda item: item[0][1]):
                table_name = key[1]

                objects.append(
                    ObjectMeta(
                        database=database,
                        schema=schema_name,
                        name=table_name,
                        object_type="TABLE",
                        columns=self._to_columns(raw_columns),
                        primary_key=(pks.get(key) or {}).get("constrained_columns") or [],
                        foreign_keys=self._to_foreign_keys(fks.get(key, []), schema_name),
                        indexes=self._to_indexes(indexes.get(key, [])),
                        comment=(comments.get(key) or {}).get("text"),
                    )
                )

        return objects

    # ------------------------------------------------------------------
    # Views
    # ------------------------------------------------------------------
    def get_views(self) -> list[ObjectMeta]:
        objects = []
        database = self._get_database_name()

        for schema_name in self._schemas_to_scan():
            columns = self._bulk("get_multi_columns", schema_name, ObjectKind.VIEW)

            for key, raw_columns in sorted(columns.items(), key=lambda item: item[0][1]):
                view_name = key[1]

                obj = ObjectMeta(
                    database=database,
                    schema=schema_name,
                    name=view_name,
                    object_type="VIEW",
                    columns=self._to_columns(raw_columns),
                    ddl=self._get_view_definition(view_name, schema_name),
                )
                obj.sources = self._get_view_sources(
                    obj.ddl,
                    schema_name,
                    database,
                    obj.fqn,
                )
                objects.append(obj)

        return objects

    def _get_view_definition(
        self,
        view_name: str,
        schema_name: str,
    ) -> str | None:
        return self._safe(
            self.inspector.get_view_definition,
            None,
            view_name,
            schema=schema_name,
        )

    def _get_view_sources(
        self,
        definition: str | None,
        default_schema: str,
        database: str,
        view_fqn: str,
    ) -> list[str]:
        if not definition:
            return []

        try:
            parsed = sqlglot.parse_one(
                definition,
                read=self.source.sqlglot_dialect,
            )
        except sqlglot.ParseError:
            return []

        cte_names = {
            cte.alias_or_name.casefold()
            for cte in parsed.find_all(exp.CTE)
        }

        sources = set()

        for table in parsed.find_all(exp.Table):
            if table.name.casefold() in cte_names:
                continue

            schema = table.db or default_schema
            source_fqn = f"{database}.{schema}.{table.name}"

            if source_fqn.casefold() != view_fqn.casefold():
                sources.add(source_fqn)

        return sorted(sources)

    # ------------------------------------------------------------------
    # Everything together
    # ------------------------------------------------------------------
    def get_all_objects(self) -> list[ObjectMeta]:
        tables = self.get_tables()
        views = self.get_views()

        return tables + views