from sqlrag.sources.sql_source import SQLAlchemySource
from sqlrag.sources.sqlalchemy_metadata_source import SQLAlchemyMetadataSource  # adjust path

source = SQLAlchemySource("sqlite:///demo.db")
metadata = SQLAlchemyMetadataSource(source)

for obj in metadata.get_all_objects():
    print("-----")
    print("FQN:        ", obj.fqn)
    print("Type:       ", obj.object_type)
    print("Columns:    ", [c.name for c in obj.columns])
    print("Primary key:", obj.primary_key)
    print("Foreign keys:", [(fk.columns, fk.ref_fqn) for fk in obj.foreign_keys])
    print("Indexes:    ", [(i.name, i.columns) for i in obj.indexes])
    print("Comment:    ", obj.comment)
    print("View sources:", obj.sources)

for obj in metadata.get_all_objects():
    assert len(obj.fqn.split(".")) == 3, f"Bad FQN: {obj.fqn}"
print("All FQNs have 3 parts")

import logging
import sys

logging.basicConfig(stream=sys.stderr, level=logging.WARNING)

def broken(*args, **kwargs):
    raise NotImplementedError("this engine cannot list indexes")

metadata.inspector.get_multi_indexes = broken   # replace the real method with a broken one

objects = metadata.get_all_objects()
print("Survived with", len(objects), "objects")
assert all(obj.indexes == [] for obj in objects)
print("Indexes degraded to empty lists, no crash")