
from sqlrag.sources.base import ObjectMeta, ForeignKeyMeta
from sqlrag.schema.graph import SchemaGraph
from sqlrag.parser.sqlglot_parser import SQLGlotParser
from sqlrag.Planner.query_planner import QueryPlanner
from sqlrag.Planner.join_planner import generate_from_clause,generate_table_aliases
from sqlrag.dialects.postgres import PostgreSQLDialect
from sqlrag.dialects.register_defaults import registry
def build_test_schema_graph():

    client = ObjectMeta(
        database="berka_db",
        schema="berka",
        name="client",
        object_type="table",
    )

    disp = ObjectMeta(
        database="berka_db",
        schema="berka",
        name="disp",
        object_type="table",
        foreign_keys=[
            ForeignKeyMeta(
                columns=["client_id"],
                ref_fqn="berka_db.berka.client",
                ref_columns=["client_id"],
            ),
            ForeignKeyMeta(
                columns=["account_id"],
                ref_fqn="berka_db.berka.account",
                ref_columns=["account_id"],
            ),
        ],
    )

    account = ObjectMeta(
        database="berka_db",
        schema="berka",
        name="account",
        object_type="table",
        foreign_keys=[
            ForeignKeyMeta(
                columns=["district_id"],
                ref_fqn="berka_db.berka.district",
                ref_columns=["district_id"],
            ),
        ],
    )

    loan = ObjectMeta(
        database="berka_db",
        schema="berka",
        name="loan",
        object_type="table",
        foreign_keys=[
            ForeignKeyMeta(
                columns=["account_id"],
                ref_fqn="berka_db.berka.account",
                ref_columns=["account_id"],
            ),
        ],
    )

    district = ObjectMeta(
        database="berka_db",
        schema="berka",
        name="district",
        object_type="table",
    )

    return SchemaGraph([client, disp, account, loan, district])


def main():
    dialect = registry.get("postgres")
    parser = SQLGlotParser(dialect)
    graph = build_test_schema_graph()
    planner = QueryPlanner(parser, graph, dialect)
    
    sql = """
    SELECT c.client_id, l.amount
    FROM berka.client c, berka.loan l;
    
     """
    parsed = parser.parse(sql)

    print("\nParsed SQL:")
    print(parsed)

    print("\nExtracted tables:")
    extracted_tables = parser.extract_tables(parsed)
    print(extracted_tables)

    print("\nSchema graph objects:")
    print(list(graph.objects.keys()))

    print("\nResolved tables:")
    resolved_tables = planner.resolve_query_tables(sql)
    print(resolved_tables)
    edges = planner.plan_joins(sql)
    print(edges)
    resolved_tables = planner.resolve_query_tables(sql)

    print("\nResolved tables:")
    for table in resolved_tables:
        print(table)

    source_fqn = resolved_tables[0]["matching_fqn"][0]
    original_aliases = {
        table["matching_fqn"][0]: table["alias"]
        for table in resolved_tables
    }

    aliases = generate_table_aliases(
        source_fqn,
        edges,
        original_aliases,
    )

    dialect = PostgreSQLDialect()

    from_clause = generate_from_clause(
        source_fqn=source_fqn,
        path=edges,
        aliases=aliases,
        dialect=dialect,
    )

    print("\nGenerated aliases:")
    print(aliases)

    print("\nGenerated FROM clause:")
    print(from_clause)

    final_sql = planner.generate_final_sql_clause(sql)
    print("\nFinal SQL:")
    print(final_sql)

    # from sqlrag.sources.sql_source import SQLAlchemySource
    # from sqlalchemy import engine,  text
    # source = SQLAlchemySource.from_env()

    # print(source.test_connection())

    # with source.engine.connect() as connection:
    #     original_result = connection.execute(
    #         text(final_sql)
    #     ).fetchall()

    #     generated_result = connection.execute(
    #         text(final_sql)
    #     ).fetchall()

    # print("Original results:", original_result)
    # print("Generated results:", generated_result)

    # print(
    #     "Results match:",
    #     original_result == generated_result
    # )
    # source.close()
if __name__ == "__main__":
    main()
