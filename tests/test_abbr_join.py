from sqlrag.sources.file_source import DDLFileSource
from sqlrag.enrichment.join_inference import infer_joins, build_abbreviation_map

for label, flag in [("WITHOUT abbreviations", False), ("WITH abbreviations", True)]:
    objects = DDLFileSource("tests/ddl_abbr", dialect="postgres").get_all_objects()
    if flag:
        print("Learned:", build_abbreviation_map(objects))
    added = infer_joins(objects, use_abbreviations=flag)
    print(f"\n{label}: {added} inferred")
    for obj in objects:
        for fk in obj.foreign_keys:
            print(f"  {obj.name}.{fk.columns} -> {fk.ref_fqn}{fk.ref_columns}")