import sqlite3
import time

from sqlrag.sources.sql_source import SQLAlchemySource
from sqlrag.sources.sqlalchemy_metadata_source import SQLAlchemyMetadataSource

# Build a database with 300 tables
conn = sqlite3.connect("bench.db")
for i in range(300):
    conn.execute(f"DROP TABLE IF EXISTS t{i}")
    conn.execute(f"CREATE TABLE t{i} (id INTEGER PRIMARY KEY, name TEXT, amount REAL)")
conn.commit()
conn.close()

source = SQLAlchemySource("sqlite:///bench.db")
metadata = SQLAlchemyMetadataSource(source)

start = time.perf_counter()
objects = metadata.get_all_objects()
elapsed = time.perf_counter() - start

print(f"{len(objects)} objects in {elapsed:.2f} seconds")