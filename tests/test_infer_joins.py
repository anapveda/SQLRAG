from sqlrag.sources.file_source import DDLFileSource
from sqlrag.enrichment.join_inference import infer_joins
from sqlrag.schema.graph import SchemaGraph
from sqlrag.schema.traversal import find_join_path

objects = DDLFileSource("tests/ddl_nofk", dialect="postgres").get_all_objects()

print("Foreign keys BEFORE:", sum(len(o.foreign_keys) for o in objects))
added = infer_joins(objects)
print("Inferred:", added)

for obj in objects:
    for fk in obj.foreign_keys:
        print(f"  {obj.name}.{fk.columns} -> {fk.ref_fqn}{fk.ref_columns} inferred={fk.inferred}")

graph = SchemaGraph(objects)
path = find_join_path(graph, "ddl_nofk.shop.order_items", "ddl_nofk.shop.customers")
print("Path:", [(e.source_fqn.split('.')[-1], e.target_fqn.split('.')[-1], e.inferred) for e in path])