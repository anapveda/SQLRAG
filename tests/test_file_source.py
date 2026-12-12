from sqlrag.sources.file_source import DDLFileSource

source = DDLFileSource("tests/ddl_demo", dialect="postgres")

for obj in source.get_all_objects():
    print("-----")
    print("FQN:         ", obj.fqn)
    print("Type:        ", obj.object_type)
    print("Columns:     ", [(c.name, c.data_type, c.nullable) for c in obj.columns])
    print("Primary key: ", obj.primary_key)
    print("Foreign keys:", [(fk.columns, fk.ref_fqn, fk.ref_columns) for fk in obj.foreign_keys])
    print("Indexes:     ", [(i.name, i.columns, i.unique) for i in obj.indexes])
    print("View sources:", obj.sources)