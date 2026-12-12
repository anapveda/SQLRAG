from sqlrag.sources.sql_source import SQLAlchemySource
from sqlrag.sources.sqlalchemy_metadata_source import SQLAlchemyMetadataSource


def main():
    source = SQLAlchemySource.from_env()

    try:
        metadata_source = SQLAlchemyMetadataSource(source)
        tables = metadata_source.get_tables()

        print(f"Total tables discovered: {len(tables)}")

        for table in tables:
            print(f"\nTable: {table.fqn}")
            print("Columns:", len(table.columns))
            print("Primary Key:", table.primary_key)
            print("Foreign Keys:", len(table.foreign_keys))
            print("Indexes:", len(table.indexes))

        views = metadata_source.get_views()
        print(f"\nTotal views discovered: {len(views)}")
        for view in views:
            print(f"\nView: {view.fqn}")
            print("Columns:", [c.name for c in view.columns])
        objects = metadata_source.get_all_objects()
        print(f"\nTotal database objects: {len(objects)}")
        for obj in objects:
             print(f"{obj.object_type}: {obj.fqn} " f"| Columns: {len(obj.columns)}")    
    finally:
        source.close()


if __name__ == "__main__":
    main()
