from sqlrag.sources.sqlalchemy_metadata_source import SQLAlchemyMetadataSource
from sqlrag.sources.sql_source import SQLAlchemySource

def test_discovers_tables_views_and_foreign_keys():
    source = SQLAlchemySource("sqlite:///:memory:")

    try:
        with source.engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE parent (id INTEGER PRIMARY KEY)"
            )
            connection.exec_driver_sql(
                "CREATE TABLE child (parent_id INTEGER REFERENCES parent(id))"
            )
            connection.exec_driver_sql(
                "CREATE VIEW child_view AS SELECT parent_id FROM child"
            )

        metadata_source = SQLAlchemyMetadataSource(source)
        objects = metadata_source.get_all_objects()
        objects_by_name = {obj.name: obj for obj in objects}

        assert set(objects_by_name) == {"parent", "child", "child_view"}
        assert objects_by_name["child"].foreign_keys[0].ref_fqn == (
            ":memory:.main.parent"
        )
        assert objects_by_name["child_view"].object_type == "VIEW"
        assert objects_by_name["child_view"].ddl
        assert objects_by_name["child_view"].sources == [
            ":memory:.main.child"
        ]
    finally:
        source.close()


def test_detects_sqlglot_dialect_from_engine():
    source = SQLAlchemySource("sqlite://")
    try:
        assert source.sqlglot_dialect == "sqlite"
    finally:
        source.close()