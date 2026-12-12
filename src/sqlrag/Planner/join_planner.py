
from sqlrag.schema.graph import JoinEdge
from sqlrag.dialects.base import SQLDialect


def generate_table_aliases(
    source_fqn: str,
    path: list[JoinEdge],
    original_aliases: dict[str, str] | None = None,
) -> dict[str, str]:
    """
    Preserve original SQL aliases and generate aliases
    for intermediate tables discovered through BFS.
    """

    tables = [source_fqn]

    for edge in path:
        if edge.source_fqn not in tables:
            tables.append(edge.source_fqn)

        if edge.target_fqn not in tables:
            tables.append(edge.target_fqn)

    # Start with aliases extracted from the user's SQL.
    aliases = original_aliases.copy() if original_aliases else {}

    # Generate aliases only for tables without an existing alias.
    index = 0

    for table in tables:
        if table not in aliases:
            alias = f"t{index}"

            while alias in aliases.values():
                index += 1
                alias = f"t{index}"

            aliases[table] = alias
            index += 1

    return aliases


def generate_join_conditions(
    path: list[JoinEdge],
    aliases: dict[str, str]
) -> list[str]:
    """
    Generate SQL JOIN conditions from foreign-key edges.
    Supports composite foreign keys.
    """

    conditions = []

    for edge in path:

        source_alias = aliases[edge.source_fqn]

        target_alias = aliases[edge.target_fqn]

        column_conditions = []

        for source_col, target_col in zip(
            edge.source_columns,
            edge.target_columns,
        ):
            column_conditions.append(
                f"{source_alias}.{source_col} = "
                f"{target_alias}.{target_col}"
            )

        condition = " AND ".join(column_conditions)

        conditions.append(condition)

    return conditions


# FROM berka_db.berka.client t0
# JOIN berka_db.berka.disp t1
#     ON t0.client_id = t1.client_id
# JOIN berka_db.berka.account t2
#     ON t1.account_id = t2.account_id
# JOIN berka_db.berka.loan t3
#     ON t2.account_id = t3.account_id

# Database names, schema names, table names and 
# column names should be quoted correctly.
# This avoids problems when identifiers contain uppercase
# letters, reserved keywords, or special characters.
def generate_from_clause(
    source_fqn: str,
    path: list[JoinEdge],
    aliases: dict[str, str],
    dialect: SQLDialect
) -> str:
    """
    Generate database-independent FROM and JOIN structure.
    Database-specific rendering is delegated to the dialect.
    """

    source_alias = aliases[source_fqn]

    sql = (

        f"FROM {dialect.render_table_name(source_fqn)} "
        f"{dialect.quote_identifier(source_alias)}"
    )

    joined_tables = {source_fqn}

    for edge in path:

        validate_join_edge(edge)

        if edge.source_fqn in joined_tables and edge.target_fqn in joined_tables:
            continue

        if edge.source_fqn in joined_tables:
            new_table = edge.target_fqn
        elif edge.target_fqn in joined_tables:
            new_table = edge.source_fqn
        else:
            raise ValueError(
                "Join path contains disconnected edges"
            )

        on_clause = get_join_condition(
            edge,
            aliases,
            dialect,
        )

        sql += (
            f"\nJOIN {dialect.render_table_name(new_table)} "
            f"{dialect.quote_identifier(aliases[new_table])}"
            f"\n    ON {on_clause}"
        )

        joined_tables.add(new_table)

    return sql


# A composite foreign key may contain multiple columns:
# source columns: [column_a, column_b]
# target columns: [column_x, column_y]


# The correct conditions are:
# source.column_a = target.column_x
# AND source.column_b = target.column_y

def validate_join_edge(edge: JoinEdge) -> None:
    """
    Validate foreign-key column mappings.
    """

    if not edge.source_columns:
        raise ValueError(
            f"No source columns for {edge.source_fqn}"
        )

    if len(edge.source_columns) != len(edge.target_columns):
        raise ValueError(
            f"Column count mismatch: "
            f"{edge.source_fqn} -> {edge.target_fqn}"

        )







def get_join_condition(
    edge: JoinEdge,
    aliases: dict[str, str],
    dialect: SQLDialect,
) -> str:
    """
    Generate the ON condition using the original
    foreign-key column mapping.

    """

    validate_join_edge(edge)

    source_alias = aliases[edge.source_fqn]
    target_alias = aliases[edge.target_fqn]

    conditions = []

    for source_col, target_col in zip(
        edge.source_columns,
        edge.target_columns,
    ):
        conditions.append(
            f"{dialect.quote_identifier(source_alias)}."
            f"{dialect.quote_identifier(source_col)} = "
            f"{dialect.quote_identifier(target_alias)}."
            f"{dialect.quote_identifier(target_col)}"
        )

    return " AND ".join(conditions)


def collect_unique_edges(
    paths: list[list[JoinEdge]]
) -> list[JoinEdge]:

    unique_edges = []
    seen = set()


    for path in paths:
        for edge in path:

            edge_id = edge.identity()

            if edge_id not in seen:
                seen.add(edge_id)
                unique_edges.append(edge)

    return unique_edges