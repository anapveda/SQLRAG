import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError
from sqlrag.dialects.base import SQLDialect


class SQLGlotParser:
    """
    Generic SQL parser powered by SQLGlot.

    Responsible for converting SQL text into
    a structured Abstract Syntax Tree (AST).
    """
    def __init__(self, dialect: SQLDialect):
        self.dialect = dialect
    
    def extract_columns(
        self,
        parsed: exp.Expression
    ) -> list[dict]:

        columns = []

        for column in parsed.find_all(exp.Column):

            columns.append({
                "column": column.name,
                "table_alias": column.table or None,
                "database": column.db or None,
                "catalog": column.catalog or None
            })

        return columns



    def resolve_columns(
        self,
        parsed: exp.Expression,
        dialect: SQLDialect | None = None,
    ) -> list[dict]:
        tables = self.extract_tables(parsed, dialect or self.dialect)


        alias_mapping = {
            table["alias"] or table["table"]: table["table"]
            for table in tables
        }

        columns = self.extract_columns(parsed)

        resolved_columns = []

        for column in columns:

            alias = column["table_alias"]

            actual_table = alias_mapping.get(alias) if alias else None

            resolved_columns.append({
                "table": actual_table,
                "table_alias": alias,
                "column": column["column"],
                "resolved": actual_table is not None
            })

        return resolved_columns



    def extract_joins(
        self,
        parsed: exp.Expression
    ) -> list[dict]:

        joins = []

        for join in parsed.args.get("joins", []):

            on_condition = join.args.get("on")

            join_info = {
                "table": join.this.name if isinstance(join.this, exp.Table) else None,
                "alias": join.this.alias if isinstance(join.this, exp.Table) else None,
                "side": join.args.get("side"),
                "kind": join.args.get("kind"),
                "conditions": []
            }

            if on_condition:

                for condition in on_condition.walk():

                    if isinstance(condition, exp.EQ):

                        left = condition.left
                        right = condition.right

                        if isinstance(left, exp.Column) and isinstance(right, exp.Column):

                            join_info["conditions"].append({
                                "left_table_alias": left.table or None,
                                "left_column": left.name,
                                "right_table_alias": right.table or None,
                                "right_column": right.name
                            })

            joins.append(join_info)

        return joins



    def extract_filters(
        self,
        parsed: exp.Expression
    ) -> list[dict]:

        filters = []

        where_clause = parsed.args.get("where")

        if not where_clause:
            return filters

        for condition in where_clause.walk():

            if isinstance(condition, (exp.EQ, exp.GT, exp.GTE, exp.LT, exp.LTE, exp.NEQ)):

                left = condition.left
                right = condition.right

                filters.append({
                    "operator": condition.key,
                    "left": left.sql(),
                    "right": right.sql()
                })

        return filters

    def extract_group_by(
        self,
        parsed: exp.Expression
    ) -> list[str]:

        group_clause = parsed.args.get("group")

        if not group_clause:
            return []

        columns = []

        for expression in group_clause.expressions:

            for column in expression.find_all(exp.Column):
                columns.append(column.name)

        return columns



    def extract_having(
        self,
        parsed: exp.Expression
    ) -> str | None:

        having_clause = parsed.args.get("having")

        if not having_clause:
            return None

        return having_clause.this.sql()

    def extract_pagination(
        self,
        parsed: exp.Expression
    ) -> dict:

        limit_clause = parsed.args.get("limit")
        offset_clause = parsed.args.get("offset")

        limit_value = None
        offset_value = None

        if limit_clause:
            limit_value = limit_clause.expression

        if offset_clause:
            offset_value = offset_clause.expression

        return {
            "limit": limit_value.this if limit_value else None,
            "offset": offset_value.this if offset_value else None
        }

    def extract_aggregates(
        self,
        parsed: exp.Expression
    ) -> list[dict]:

        aggregates = []

        aggregate_types = (
            exp.Count,
            exp.Sum,
            exp.Avg,
            exp.Min,
            exp.Max
        )

        for node in parsed.walk():

            if isinstance(node, aggregate_types):

                aggregates.append({
                    "function": node.key.upper(),
                    "expression": node.sql()
                })

        return aggregates

    def extract_order_by(
        self,
        parsed: exp.Expression
    ) -> list[dict]:

        order_clause = parsed.args.get("order")

        if not order_clause:
            return []

        ordering = []

        for expression in order_clause.expressions:

            ordering.append({
                "expression": expression.this.sql(),
                "descending": expression.args.get("desc", False)
            })

        return ordering



    def extract_distinct(
        self,
        parsed: exp.Expression
    ) -> bool:

        return parsed.args.get("distinct") is not None

    def extract_subqueries(
        self,
        parsed: exp.Expression
    ) -> list[dict]:

        subqueries = []

        for subquery in parsed.find_all(exp.Subquery):

            inner_query = subquery.this

            subqueries.append({
                "type": type(inner_query).__name__,
                "sql": inner_query.sql()
            })

        return subqueries

    def extract_ctes(
        self,
        parsed: exp.Expression
    ) -> list[dict]:

        ctes = []

        with_clause = parsed.args.get("with_")

        if not with_clause:
            return ctes

        for cte in with_clause.expressions:

            ctes.append({
                "name": cte.alias,
                "query": cte.this.sql()
            })

        return ctes

    
    def analyze(
        self,
        sql: str,
        dialect: SQLDialect | None = None,
    ) -> dict:
        """
        Parse SQL and extract its structural information.
        """
        dialect_impl = dialect or self.dialect
        parsed = self.parse(sql, dialect_impl)

        self.validate_select(parsed)
        return {
            "tables": self.extract_tables(parsed, dialect_impl),
            "columns": self.extract_columns(parsed),
            "resolved_columns": self.resolve_columns(parsed, dialect_impl),
            "joins": self.extract_joins(parsed),
            "filters": self.extract_filters(parsed),
            "group_by": self.extract_group_by(parsed),
            "having": self.extract_having(parsed),
            "pagination": self.extract_pagination(parsed),
            "aggregates": self.extract_aggregates(parsed),
            "order_by": self.extract_order_by(parsed),
            "distinct": self.extract_distinct(parsed),
            "subqueries": self.extract_subqueries(parsed),
            "ctes": self.extract_ctes(parsed),
        }

    def validate_select(self, parsed: exp.Expression) -> bool:
        allowed_types = (
        exp.Select,
        exp.Union,
        exp.Intersect,
        exp.Except
    )
        if isinstance(parsed, exp.Block):
            statements = parsed.expressions
        else:
         statements = [parsed]

        if not statements:
         raise ValueError("SQL query contains no statements")
        for statement in statements:
           if not isinstance(statement, allowed_types):
            raise ValueError(
                f"Unsupported SQL statement: "
                f"{type(statement).__name__}"
            )
        return True

    def parse(
        self,
        sql: str,
        dialect: SQLDialect | None = None,
    ) -> exp.Expression:
        if not isinstance(sql, str) or not sql.strip():
            raise ValueError("SQL query cannot be empty")

        selected_dialect = dialect or self.dialect

        try:
            return sqlglot.parse_one(
                sql,
                read=selected_dialect.sqlglot_dialect,
            )
        except ParseError as exc:
            raise ValueError(f"Unable to parse SQL: {exc}") from exc

    def extract_tables(
        self,
        parsed: exp.Expression,
        dialect: SQLDialect | None = None,
    ) -> list[dict]:
        dialect_impl = dialect or self.dialect
        tables = []

        for table in parsed.find_all(exp.Table):
            table_info = dialect_impl.resolve_table_parts(table)
            table_info["alias"] = table.alias or None
            tables.append(table_info)

        return tables