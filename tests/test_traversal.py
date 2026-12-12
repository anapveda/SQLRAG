import sqlglot

from sqlrag.schema.graph import SchemaGraph
from sqlrag.schema.traversal import find_join_path
from sqlrag.sources.sqlalchemy_metadata_source import SQLAlchemyMetadataSource
from sqlrag.sources.sql_source import SQLAlchemySource
from sqlrag.Planner.join_planner import generate_from_clause, generate_table_aliases,generate_join_conditions, get_join_condition
from sqlrag.dialects.postgres import PostgreSQLDialect
from sqlrag.dialects.snowflake import SnowflakeDialect
from sqlrag.schema.graph import JoinEdge

objects = SQLAlchemyMetadataSource(SQLAlchemySource.from_env()).get_all_objects()
# Build graph using actual PostgreSQL metadata
graph = SchemaGraph(objects)
dialect = PostgreSQLDialect()

print("\nTables discovered:")
for fqn in graph.objects:
    print(fqn)

print("\nForeign key relationships:")
for edge in graph.get_edges():
    print(
        edge.source_fqn,
        edge.source_columns,
        "->",
        edge.target_fqn,
        edge.target_columns
    )

source_table = "berka_db.berka.client"
target_table = "berka_db.berka.loan"

path = find_join_path(
    graph,
    source_table,
    target_table
)

if path is None:
    print("No join path found.")

elif len(path) == 0:
    print("Both tables are the same.")

else:
    print("\nJoin path found:")

    for edge in path:
        print(
            f"{edge.source_fqn} "
            f"({edge.source_columns}) -> "
            f"{edge.target_fqn} "
            f"({edge.target_columns})"
        )
source_table = "berka_db.berka.client"
target_table = "berka_db.berka.loan"

path = find_join_path(graph, source_table, target_table)

if path is None:
    print("No join path found.")
else:
    aliases = generate_table_aliases(source_table, path)

    conditions = generate_join_conditions(path, aliases)

    print("\nAliases:")
    print(aliases)

    print("\nJOIN conditions:")

    for condition in conditions:
        print(condition)

    from_clause = generate_from_clause(
        source_table,
    path,
    aliases,
    dialect
    )    
    print("\nGenerated SQL:")
    print(from_clause)  


table = "berka_db.berka.account"

postgres = PostgreSQLDialect()
snowflake = SnowflakeDialect()

print("PostgreSQL:")
print(postgres.render_table_name(table))

print("\nSnowflake:")
print(snowflake.render_table_name(table))



path = find_join_path(
    graph,
    "berka_db.berka.client",
    "berka_db.berka.loan"
)

aliases = generate_table_aliases(
    "berka_db.berka.client",
    path
)

print(
    generate_from_clause(
        "berka_db.berka.client",
        path,
        aliases,
        PostgreSQLDialect()
    )
)

source_table = "berka_db.berka.loan"
target_table = "berka_db.berka.client"

path = find_join_path(graph, source_table, target_table)

aliases = generate_table_aliases(source_table, path)

print(
    generate_from_clause(
        source_table,
        path,
        aliases,
        PostgreSQLDialect()
    )
)


edge = JoinEdge(
    source_fqn="berka_db.berka.order_item",
    target_fqn="berka_db.berka.product_order",
    source_columns=["order_id", "product_id"],
    target_columns=["order_id", "product_id"],
)

aliases = {
    "berka_db.berka.order_item": "t0",
    "berka_db.berka.product_order": "t1",
}

print(
    get_join_condition(
        edge,
        aliases,
        PostgreSQLDialect(),
    )
)

