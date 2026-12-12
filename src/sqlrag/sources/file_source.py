import logging
from pathlib import Path

import sqlglot
from sqlglot import exp

from sqlrag.sources.base import (
    ColumnMeta,
    ForeignKeyMeta,
    IndexMeta,
    ObjectMeta,
)

logger = logging.getLogger(__name__)


class DDLFileSource:
    """
    Reads a folder of .sql files and builds the same ObjectMeta
    objects as the live-database source. No database connection needed.
    """

    def __init__(
        self,
        folder: str,
        dialect: str = "postgres",
        default_schema: str = "public",
        database_name: str | None = None,
    ):
        self.folder = Path(folder)
        self.dialect = dialect
        self.default_schema = default_schema
        # No real database here, so use the folder name.
        self.database = database_name or self.folder.name

    # ------------------------------------------------------------------
    # Small helpers
    # ------------------------------------------------------------------
    def _fqn(self, table: exp.Table) -> str:
        schema = table.db or self.default_schema
        return f"{self.database}.{schema}.{table.name}"

    def _read_statements(self):
        """Yield every parsed statement from every .sql file."""
        for path in sorted(self.folder.rglob("*.sql")):
            text = path.read_text(encoding="utf-8", errors="replace")
            try:
                statements = sqlglot.parse(text, read=self.dialect)
            except sqlglot.errors.SqlglotError as exc:
                # One bad file must not stop the whole ingest.
                logger.warning("Skipped %s: %s", path.name, exc)
                continue

            for statement in statements:
                if isinstance(statement, exp.Create):
                    yield statement

    # ------------------------------------------------------------------
    # CREATE TABLE
    # ------------------------------------------------------------------
    def _build_table(self, create: exp.Create) -> ObjectMeta:
        schema_node = create.this              # exp.Schema: table + its parts
        table = schema_node.this               # exp.Table: the name

        obj = ObjectMeta(
            database=self.database,
            schema=table.db or self.default_schema,
            name=table.name,
            object_type="TABLE",
        )

        for part in schema_node.expressions:

            # A column, e.g.  email TEXT NOT NULL
            if isinstance(part, exp.ColumnDef):
                self._add_column(obj, part)

            # Table-level:  PRIMARY KEY (a, b)
            elif isinstance(part, exp.PrimaryKey):
                obj.primary_key = [c.name for c in part.expressions]

            # Table-level:  FOREIGN KEY (a) REFERENCES other (b)
            elif isinstance(part, exp.ForeignKey):
                reference = part.args.get("reference")
                if reference is not None:
                    obj.foreign_keys.append(
                        self._make_foreign_key(
                            [c.name for c in part.expressions], reference
                        )
                    )

        # A primary-key column can never be null.
        pk = {c.casefold() for c in obj.primary_key}
        for column in obj.columns:
            if column.name.casefold() in pk:
                column.nullable = False

        return obj

    def _add_column(self, obj: ObjectMeta, column_def: exp.ColumnDef) -> None:
        name = column_def.name
        kind = column_def.args.get("kind")
        data_type = kind.sql(dialect=self.dialect) if kind else "UNKNOWN"
        nullable = True

        for constraint in column_def.args.get("constraints") or []:
            rule = constraint.kind

            if isinstance(rule, exp.NotNullColumnConstraint):
                nullable = False

            elif isinstance(rule, exp.PrimaryKeyColumnConstraint):
                obj.primary_key.append(name)

            # Inline:  customer_id INT REFERENCES customers (customer_id)
            elif isinstance(rule, exp.Reference):
                obj.foreign_keys.append(self._make_foreign_key([name], rule))

        obj.columns.append(ColumnMeta(name=name, data_type=data_type, nullable=nullable))

    def _make_foreign_key(self, columns, reference: exp.Reference) -> ForeignKeyMeta:
        target = reference.this                # exp.Schema: table + columns
        ref_table = target.this                # exp.Table
        ref_columns = [c.name for c in target.expressions]

        return ForeignKeyMeta(
            columns=columns,
            ref_fqn=self._fqn(ref_table),
            ref_columns=ref_columns,
            inferred=False,
        )

    # ------------------------------------------------------------------
    # CREATE VIEW
    # ------------------------------------------------------------------
    def _build_view(self, create: exp.Create) -> ObjectMeta:
        table = create.this
        if isinstance(table, exp.Schema):      # view with a column list
            table = table.this

        obj = ObjectMeta(
            database=self.database,
            schema=table.db or self.default_schema,
            name=table.name,
            object_type="VIEW",
            ddl=create.expression.sql(dialect=self.dialect),
        )

        body = create.expression
        cte_names = {c.alias_or_name.casefold() for c in body.find_all(exp.CTE)}

        sources = set()
        for source_table in body.find_all(exp.Table):
            if source_table.name.casefold() in cte_names:
                continue
            fqn = self._fqn(source_table)
            if fqn.casefold() != obj.fqn.casefold():
                sources.add(fqn)

        obj.sources = sorted(sources)

        # A view has no column list in its DDL, so use the SELECT's output
        # names. The real types are unknown without a database.
        obj.columns = [
            ColumnMeta(name=item.alias_or_name, data_type="UNKNOWN")
            for item in body.selects
            if item.alias_or_name
        ]
        return obj

    # ------------------------------------------------------------------
    # CREATE INDEX
    # ------------------------------------------------------------------
    def _build_index(self, create: exp.Create):
        index = create.this
        table = index.args.get("table")
        params = index.args.get("params")
        if table is None or params is None:
            return None

        columns = [c.name for c in params.args.get("columns") or [] if c.name]
        meta = IndexMeta(
            name=index.name or "unnamed",
            columns=columns,
            unique=bool(create.args.get("unique")),
        )
        return self._fqn(table), meta

    # ------------------------------------------------------------------
    # Main entry
    # ------------------------------------------------------------------
    def get_all_objects(self) -> list[ObjectMeta]:
        objects = {}
        pending_indexes = []

        for create in self._read_statements():
            kind = (create.args.get("kind") or "").upper()

            if kind == "TABLE":
                obj = self._build_table(create)
                objects[obj.fqn] = obj

            elif kind == "VIEW":
                obj = self._build_view(create)
                objects[obj.fqn] = obj

            elif kind == "INDEX":
                result = self._build_index(create)
                if result:
                    pending_indexes.append(result)

        # Indexes may appear before their table, so attach them last.
        for table_fqn, index_meta in pending_indexes:
            if table_fqn in objects:
                objects[table_fqn].indexes.append(index_meta)
            else:
                logger.warning("Index %s refers to unknown table %s",
                               index_meta.name, table_fqn)

        return list(objects.values())