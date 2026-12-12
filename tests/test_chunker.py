from sqlrag.sources.file_source import DDLFileSource
from sqlrag.enrichment.join_inference import infer_joins, build_abbreviation_map
from sqlrag.enrichment.Chunker import Chunker, estimate_tokens

objects = DDLFileSource("tests/ddl_abbr", dialect="postgres").get_all_objects()
abbreviations = build_abbreviation_map(objects)
infer_joins(objects)

chunker = Chunker(abbreviations)
orders = next(o for o in objects if o.name == "orders")

for chunk in chunker.chunk(orders):
    print(f"[{chunk.level}] id={chunk.chunk_id}  tokens={estimate_tokens(chunk.text)}")
    print(chunk.text)
    print()

print("Metadata of the parent:")
for k, v in chunker.chunk(orders)[0].metadata.items():
    print(f"  {k}: {v}")

# Budget check on a very wide table
from sqlrag.sources.base import ObjectMeta, ColumnMeta
wide = ObjectMeta("db", "s", "wide", "TABLE",
    columns=[ColumnMeta(f"column_number_{i}", "INT") for i in range(100)],
    primary_key=["column_number_0"])
parent = chunker.chunk(wide)[0]
print("\nWide table parent tokens:", estimate_tokens(parent.text))
print("Keeps primary key line:", "Primary key" in parent.text, "| ends with:", parent.text[-12:])
assert estimate_tokens(parent.text) <= 200, "parent over budget"
print("Budget respected")