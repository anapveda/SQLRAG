
from sqlrag.Planner.query_planner import QueryPlanner
from sqlrag.Planner.join_planner import collect_unique_edges
from sqlrag.dialects.register_defaults import registry
from sqlrag.parser.sqlglot_parser import SQLGlotParser
from sqlrag.sources.sql_source import SQLAlchemySource
from sqlrag.sources.sqlalchemy_metadata_source import SQLAlchemyMetadataSource
from sqlrag.schema.graph import JoinEdge, SchemaGraph
from sqlrag.enrichment.identifier_segmenter import (
    build_vocabulary_from_schema,
    segment_identifier,
)

def main():
    source = SQLAlchemySource.from_env()

    try:
        metadata_source = SQLAlchemyMetadataSource(source)

        objects = metadata_source.get_all_objects()

        graph = SchemaGraph(objects)
        dialect = registry.get("postgres")
        parser = SQLGlotParser(dialect)
        planner = QueryPlanner(parser, graph, dialect)

        print("Total objects:", len(graph.objects))
        print("Total relationships:", len(graph.edges))

        for edge in graph.get_edges():
            print(
                f"\n{edge.source_fqn}"
                f" ({edge.source_columns})"
                f" --> {edge.target_fqn}"
                f" ({edge.target_columns})"
            )

        print("\nRelationship graph created successfully.")
        edge1 = JoinEdge(
          source_fqn="orders",
          target_fqn="customers",
          source_columns=["customer_ref"],
          target_columns=["customer_id"],
        )

        edge2 = JoinEdge(
          source_fqn="customers",
          target_fqn="orders",
          source_columns=["customer_id"],
          target_columns=["customer_ref"],
        )
        print(edge1.identity())
        print(edge2.identity())

        print(edge1.identity() == edge2.identity())

        edge1 = JoinEdge(
          "orders",
          "customers",
          ["customer_ref"],
          ["customer_id"],
        )

        edge2 = JoinEdge(
          "customers",
          "orders",
          ["customer_id"],
          ["customer_ref"],
        )

        edge3 = JoinEdge(
          "orders",
          "products",
          ["product_ref"],
          ["product_id"],
        )
        paths = [
          [edge1],
          [edge2, edge3],
        ]

        unique_edges = collect_unique_edges(paths)
        print(len(unique_edges))
        for edge in unique_edges:
         print(edge.identity())

        sql = """
          SELECT c.client_id, l.amount
           FROM client c, loan l
           """
        join_edges = planner.plan_joins(sql)
        print("Planned JOIN edges:")

        for edge in join_edges:
            print(
                edge.source_fqn,
                "->",
                edge.target_fqn,
                edge.source_columns,
                "->",
                edge.target_columns,
            )

            vocabulary = build_vocabulary_from_schema(graph)
            print("Vocabulary size:", len(vocabulary))
            print("CUST in vocabulary:", "CUST" in vocabulary)
            print("CUSTOMER in vocabulary:", "CUSTOMER" in vocabulary)

            print(
            segment_identifier("CUSTORDAMT_USD", vocabulary)
            )
    finally:
        source.close()


if __name__ == "__main__":
    main()
