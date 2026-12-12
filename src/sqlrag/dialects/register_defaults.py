from sqlrag.dialects.registry import DialectRegistry
from sqlrag.dialects.postgres import PostgreSQLDialect
from sqlrag.dialects.snowflake import SnowflakeDialect


registry = DialectRegistry()

registry.register(
    "postgres",
    PostgreSQLDialect,
    aliases=("postgresql",),
)

registry.register(
    "snowflake",
    SnowflakeDialect,
)