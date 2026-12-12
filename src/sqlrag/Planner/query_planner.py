from sqlglot import exp
from sqlrag.Planner.join_planner import generate_from_clause, generate_table_aliases
from sqlrag.Planner.join_planner import collect_unique_edges
from sqlrag.schema.traversal import find_join_path
from sqlrag.dialects.base import SQLDialect


class QueryPlanner:
    """
    Coordinates SQL parsing, schema understanding,
    and JOIN planning.
    """

    def __init__(self, sql_parser, schema_graph, dialect: SQLDialect):
        if sql_parser.dialect is not dialect:
            raise ValueError(
                "SQL parser and query planner must share the same dialect instance"
            )

        self.sql_parser = sql_parser
        self.schema_graph = schema_graph
        self.dialect = dialect

    def extract_query_tables(
        self,
        sql: str,
        dialect: SQLDialect | None = None,
    ) -> list[dict]:
        dialect_impl = dialect or self.dialect
        parsed = self.sql_parser.parse(sql, dialect_impl)
        tables = self.sql_parser.extract_tables(parsed, dialect_impl)
        return tables

    def resolve_query_tables(
        self,
        sql: str,
        dialect: SQLDialect | None = None,
    ) -> list[dict]:
        tables = self.extract_query_tables(sql, dialect)
        resolved_tables = []
        for table in tables:
            table_name = table["table"]
            matching_fqn = [
                fqn
                for fqn in self.schema_graph.objects
                if fqn.split(".")[-1].lower() == table_name.lower()
            ]
            resolved_tables.append(
                {
                    "table": table_name,
                    "alias": table["alias"],
                    "matching_fqn": matching_fqn,
                    "exists": len(matching_fqn) > 0,
                    "ambiguous": len(matching_fqn) > 1,
                }
            )
        return resolved_tables

    def find_table_path(self, source_fqn: str, target_fqn: str):
        return find_join_path(self.schema_graph, source_fqn, target_fqn)

    def plan_joins(
        self,
        sql: str,
        dialect: SQLDialect | None = None,
    ):
        resolved_tables = self.resolve_query_tables(sql, dialect)

        if not resolved_tables:
            return []

        source_table = resolved_tables[0]

        if not source_table["exists"] or source_table["ambiguous"]:
            raise ValueError("Source table is missing or ambiguous")

        source_fqn = source_table["matching_fqn"][0]
        paths = []

        for table in resolved_tables[1:]:
            if not table["exists"] or table["ambiguous"]:
                raise ValueError(f"Table {table['table']} is missing or ambiguous")

            target_fqn = table["matching_fqn"][0]
            path = self.find_table_path(source_fqn, target_fqn)

            if path is None:
                raise ValueError(
                    f"No JOIN path found between {source_table['table']} "
                    f"and {table['table']}"
                )

            paths.append(path)

        return collect_unique_edges(paths)

    def generate_final_sql_clause(
        self,
        sql: str,
        dialect: SQLDialect | None = None,
    ) -> str:
        selected_dialect = dialect or self.dialect

        # Parse original SQL
        parsed = self.sql_parser.parse(sql, selected_dialect)

        # Resolve tables
        resolved_tables = self.resolve_query_tables(sql, selected_dialect)

        if not resolved_tables:
            raise ValueError("No tables found in SQL query")

        # Validate source table
        source_table = resolved_tables[0]

        if not source_table["exists"] or source_table["ambiguous"]:
            raise ValueError("Source table is missing or ambiguous")

        source_fqn = source_table["matching_fqn"][0]

        # Find required JOIN edges
        edges = self.plan_joins(sql, selected_dialect)

        # Preserve original aliases
        original_aliases = {
            table["matching_fqn"][0]: table["alias"]
            for table in resolved_tables
            if table.get("alias")
        }

        # Generate aliases
        aliases = generate_table_aliases(
            source_fqn,
            edges,
            original_aliases,
        )

        # Generate FROM and JOIN clause
        from_clause = generate_from_clause(
            source_fqn=source_fqn,
            path=edges,
            aliases=aliases,
            dialect=selected_dialect,
        )

        # Parse generated FROM and JOIN clause
        parsed_from = self.sql_parser.parse(
            f"SELECT * {from_clause}",
            selected_dialect,
        )

        # Replace original FROM and JOIN
        parsed.set("from_", parsed_from.args.get("from_"))
        parsed.set("joins", parsed_from.args.get("joins", []))

        return parsed.sql(dialect=selected_dialect.sqlglot_dialect)
