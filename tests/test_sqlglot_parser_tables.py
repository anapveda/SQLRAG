from sqlrag.dialects.postgres import PostgreSQLDialect
from sqlrag.parser.sqlglot_parser import SQLGlotParser


def test_extract_tables_uses_injected_dialect_and_returns_every_table():
    dialect = PostgreSQLDialect()
    parser = SQLGlotParser(dialect)
    parsed = parser.parse(
        "SELECT c.client_id, l.amount "
        "FROM berka.client AS c, berka.loan AS l",
    )

    tables = parser.extract_tables(parsed)

    assert tables == [
        {
            "catalog": None,
            "database": None,
            "schema": "berka",
            "table": "client",
            "alias": "c",
        },
        {
            "catalog": None,
            "database": None,
            "schema": "berka",
            "table": "loan",
            "alias": "l",
        },
    ]


def test_analyze_uses_injected_dialect():
    parser = SQLGlotParser(PostgreSQLDialect())

    result = parser.analyze(
        "SELECT c.client_id FROM berka.client AS c",
    )

    assert result["tables"][0]["table"] == "client"
    assert result["resolved_columns"] == [
        {
            "table": "client",
            "table_alias": "c",
            "column": "client_id",
            "resolved": True,
        }
    ]


def test_extract_tables_accepts_dialect_implementation():
    dialect = PostgreSQLDialect()
    parser = SQLGlotParser(dialect)
    parsed = parser.parse("SELECT * FROM berka.client")

    tables = parser.extract_tables(parsed, dialect)

    assert tables[0]["schema"] == "berka"
