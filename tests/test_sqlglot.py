from sqlrag.parser.sqlglot_parser import SQLGlotParser
from sqlglot import exp
from sqlrag.dialects.postgres import PostgreSQLDialect
from sqlrag.dialects.snowflake import SnowflakeDialect


parser = SQLGlotParser(PostgreSQLDialect())

query = """
SELECT c.client_id, l.amount
FROM client c
JOIN loan l
    ON c.client_id = l.account_id
WHERE l.amount > 100000;
"""

parsed = parser.parse(query)

print("Root node:", type(parsed).__name__)

print("\nTables:")
for table in parsed.find_all(exp.Table):
    print(table.name, table.alias)

print("\nColumns:")
for column in parsed.find_all(exp.Column):
    print(column.name, column.table)


query = """
SELECT distinct c.client_id, l.amount, COUNT(*) AS total_clients,AVG(l.account_balance) AS average_amount,
    MAX(l.amount) AS maximum_amount
FROM client c
JOIN disp d ON c.client_id = d.client_id
JOIN account a ON d.account_id = a.account_id
JOIN loan l ON a.account_id = l.account_id
WHERE c.client_id > 100
GROUP BY c.client_id,l.amount
having COUNT(*) > 10
ORDER BY c.client_id
LIMIT 10 OFFSET 20;
"""
query2 = """
SELECT distinct c.client_id
FROM client c
"""
parsed = parser.parse(query)

tables = parser.extract_tables(parsed)

print("Extracted tables:")

for table in tables:
    print(table)


print("Extracted columns:")

columns = parser.extract_columns(parsed)

for column in columns:
    print(column)


print("\nResolved columns:")

resolved = parser.resolve_columns(parsed)

for column in resolved:
    print(column)



print("\nExtracted JOINs:")

joins = parser.extract_joins(parsed)

for join in joins:
    print(join)




print("\nExtracted filters:")

filters = parser.extract_filters(parsed)

for filter_item in filters:
    print(filter_item)


print("\nGROUP BY columns:")

group_columns = parser.extract_group_by(parsed)

print(group_columns)    


parsed = parser.parse(query)

print("\nHAVING condition:")
print(parser.extract_having(parsed))

print("\nPagination:")
print(parser.extract_pagination(parsed))


print("\nAggregate functions:")

aggregates = parser.extract_aggregates(parsed)

for aggregate in aggregates:
    print(aggregate)



print("\nORDER BY:")

ordering = parser.extract_order_by(parsed)

for item in ordering:
    print(item)


print("\nDISTINCT:")
parsed2=parser.parse(query2)
print(parser.extract_distinct(parsed2))    




query = """
SELECT client_id
FROM client
WHERE district_id IN (
    SELECT district_id
    FROM district
    WHERE region = 'South'
);
"""

parsed = parser.parse(query)

print("\nSubqueries:")

subqueries = parser.extract_subqueries(parsed)

for subquery in subqueries:
    print(subquery)



query = """
WITH high_value_loans AS (
    SELECT account_id, amount
    FROM loan
    WHERE amount > 100000
)
SELECT *
FROM high_value_loans;
"""

parsed = parser.parse(query)

print("\nCTEs:")

ctes = parser.extract_ctes(parsed)

for cte in ctes:
    print(cte)


query = """
SELECT *
FROM berka_db.berka.client;
"""

parsed = parser.parse(query)

print("\nQualified table information:")

for table in parsed.find_all(exp.Table):

    print("Catalog:", table.catalog)
    print("Database:", table.db)
    print("Table:", table.name)
    print("Alias:", table.alias)

query = """
SELECT client_id
FROM berka.client
LIMIT 10;
"""

parsed = parser.parse(query)

print("PostgreSQL parsing:")
print(parsed.sql(dialect=parser.dialect.sqlglot_dialect))


query = """
SELECT client_id
FROM berka.client
LIMIT 10;
"""

snowflake_parser = SQLGlotParser(SnowflakeDialect())
parsed = snowflake_parser.parse(query)

print("\nSnowflake parsing:")
print(parsed.sql(dialect=snowflake_parser.dialect.sqlglot_dialect))




parser = SQLGlotParser(PostgreSQLDialect())

query = """
SELECT c.client_id, COUNT(l.loan_id) AS loan_count
FROM berka.client c
JOIN berka.disp d ON c.client_id = d.client_id
JOIN berka.account a ON d.account_id = a.account_id
JOIN berka.loan l ON a.account_id = l.account_id
WHERE l.amount > 100000
GROUP BY c.client_id
HAVING COUNT(l.loan_id) > 1
ORDER BY loan_count DESC
LIMIT 10;
"""

result = parser.analyze(query)

from pprint import pprint
pprint(result)


parser = SQLGlotParser(PostgreSQLDialect())

# Valid query
print(parser.analyze("SELECT * FROM client"))

# Invalid query
try:
    parser.analyze("DELETE FROM client")
except ValueError as e:
    print("Validation error:", e)


query = """
WITH high_value_loans AS (
    SELECT account_id, amount
    FROM loan
    WHERE amount > 100000
)
SELECT *
FROM high_value_loans;
"""

parsed = parser.parse(query)

print("Root node:", type(parsed).__name__)
print("Is Select:", isinstance(parsed, exp.Select))
print("Has CTE:", parsed.args.get("with_") is not None)


query = """
SELECT client_id
FROM client
WHERE district_id IN (
    SELECT district_id
    FROM district
    WHERE region = 'South'
);
"""

parsed = parser.parse(query)

print("Root node:", type(parsed).__name__)
print("Is Select:", isinstance(parsed, exp.Select))
print("Subqueries:", len(list(parsed.find_all(exp.Subquery))))


queries = {
    "SELECT": "SELECT * FROM client",
    "CTE": """
        WITH active_clients AS (
            SELECT client_id FROM client
        )
        SELECT * FROM active_clients
    """,
    "UNION": """
        SELECT client_id FROM client
        UNION
        SELECT client_id FROM disp
    """
}

for name, query in queries.items():

    parsed = parser.parse(query)

    try:
        parser.validate_select(parsed)
        print(name, "accepted:", type(parsed).__name__)

    except ValueError as e:
        print(name, "rejected:", e)


query = """
SELECT client_id FROM client
UNION ALL
SELECT client_id FROM disp;
"""

parsed = parser.parse(query)

print("Root node:", type(parsed).__name__)
print("Is Union:", isinstance(parsed, exp.Union))
print("Distinct:", parsed.args.get("distinct"))        


queries = {
    "INTERSECT": """
        SELECT client_id FROM client
        INTERSECT
        SELECT client_id FROM disp
    """,
    "EXCEPT": """
        SELECT client_id FROM client
        EXCEPT
        SELECT client_id FROM disp
    """
}

for name, query in queries.items():

    parsed = parser.parse(query)

    print(name)
    print("Root node:", type(parsed).__name__)
    print("Is Select:", isinstance(parsed, exp.Select))
    print("Is Union:", isinstance(parsed, exp.Union))
    print()


query = """
SELECT client_id FROM client
INTERSECT
SELECT client_id FROM disp
"""

parsed = parser.parse(query)

print("Root node:", type(parsed).__name__)
print("Is Intersect:", isinstance(parsed, exp.Intersect))    


queries = {
    "SELECT": "SELECT * FROM client",
    "UNION": """
        SELECT client_id FROM client
        UNION
        SELECT client_id FROM disp
    """,
    "INTERSECT": """
        SELECT client_id FROM client
        INTERSECT
        SELECT client_id FROM disp
    """,
    "EXCEPT": """
        SELECT client_id FROM client
        EXCEPT
        SELECT client_id FROM disp
    """
}

for name, query in queries.items():

    parsed = parser.parse(query)

    try:
        parser.validate_select(parsed)
        print(name, "accepted:", type(parsed).__name__)

    except ValueError as e:
        print(name, "rejected:", e)

queries = {
    "INSERT": "INSERT INTO client (client_id) VALUES (999)",
    "UPDATE": "UPDATE client SET client_id = 999",
    "DELETE": "DELETE FROM client",
    "DROP": "DROP TABLE client"
}

for name, query in queries.items():

    parsed = parser.parse(query)

    try:
        parser.validate_select(parsed)
        print(name, "accepted:", type(parsed).__name__)

    except ValueError as e:
        print(name, "rejected:", e)        



query = """
SELECT * FROM client;
DELETE FROM client;
"""

parsed = parser.parse(query)

print("Parsed root:", type(parsed).__name__)
print("Parsed SQL:", parsed.sql())        



query = """
SELECT * FROM client;
DELETE FROM client;
"""

parsed = parser.parse(query)

print("Root:", type(parsed).__name__)

print("\nIndividual statements:")

for statement in parsed.expressions:

    print("Statement type:", type(statement).__name__)
    print("SQL:", statement.sql())
    print()

queries = {
    "Single SELECT": """
        SELECT * FROM client
    """,

    "Multiple SELECTs": """
        SELECT * FROM client;
        SELECT * FROM loan;
    """,

    "SELECT + DELETE": """
        SELECT * FROM client;
        DELETE FROM client;
    """
}

for name, query in queries.items():

    parsed = parser.parse(query)

    try:
        parser.validate_select(parsed)
        print(name, "ACCEPTED")

    except ValueError as e:
        print(name, "REJECTED:", e)   


query = """
SELECT *
FROM client
WHERE client_id IN (
    DELETE FROM client
    RETURNING client_id
);
"""

try:
    parsed = parser.parse(query)

    print("Root:", type(parsed).__name__)

    for node in parsed.walk():
        if isinstance(node, (exp.Delete, exp.Insert, exp.Update, exp.Drop)):
            print("Dangerous operation found:", type(node).__name__)

    parser.validate_select(parsed)
    print("Query ACCEPTED")

except Exception as e:
    print("Query REJECTED:", e)        