import sqlglot

from sqlrag.parser.sqlglot_parser import SQLGlotParser
from sqlrag.Planner.query_planner import QueryPlanner
from sqlrag.schema.graph import SchemaGraph
from sqlrag.schema.traversal import find_join_path
from sqlrag.sources.sqlalchemy_metadata_source import SQLAlchemyMetadataSource
from sqlrag.sources.sql_source import SQLAlchemySource
from sqlrag.Planner.join_planner import generate_from_clause, generate_table_aliases,generate_join_conditions, get_join_condition
from sqlrag.dialects.register_defaults import registry
from sqlrag.schema.graph import JoinEdge

dialect = registry.get("postgres")
parser = SQLGlotParser(dialect)
objects = SQLAlchemyMetadataSource(SQLAlchemySource.from_env(), database_id="berka_db").get_all_objects()
# Build graph using actual PostgreSQL metadata
graph = SchemaGraph(objects)

planner = QueryPlanner(parser, graph, dialect)

print("Parser connected:", planner.sql_parser is parser)
print("Schema graph connected:", planner.schema_graph is graph)



query = """
SELECT c.client_id, l.amount
FROM client c
JOIN disp d ON c.client_id = d.client_id
JOIN account a ON d.account_id = a.account_id
JOIN loan l ON a.account_id = l.account_id;
"""

tables = planner.extract_query_tables(query, dialect)

for table in tables:
    print(table)

resolved = planner.resolve_query_tables(
    query,
    dialect=dialect
)

for table in resolved:
    print(table)    


query = """
SELECT c.client_id, l.amount
FROM client c
CROSS JOIN loan l;
"""

parsed = parser.parse(query)

print("Tables:")
print(parser.extract_tables(parsed))

print("\nJoins:")
print(parser.extract_joins(parsed))


source_fqn = "berka_db.berka.client"
target_fqn = "berka_db.berka.loan"

path = planner.find_table_path(
    source_fqn,
    target_fqn
)

print("Join path:")

for edge in path:
    print(
        edge.source_fqn,
        edge.source_columns,
        "->",
        edge.target_fqn,
        edge.target_columns
    )