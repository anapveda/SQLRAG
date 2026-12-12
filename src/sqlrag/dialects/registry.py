from sqlrag.dialects.base import SQLDialect
from sqlrag.dialects.postgres import PostgreSQLDialect
from sqlrag.dialects.snowflake import SnowflakeDialect


class DialectRegistry:

    def __init__(self):
        self._dialects = {}

    def register(
        self,
        name: str,
        dialect_class: type[SQLDialect],
        aliases: tuple[str, ...] = (),
    ):
        names = (name, *aliases)

        for dialect_name in names:
            key = dialect_name.lower()

            if key in self._dialects:
                raise ValueError(
                    f"Dialect already registered: {key}"
                )

            self._dialects[key] = dialect_class

    def get(self, name: str) -> SQLDialect:
        key = name.lower()

        dialect_class = self._dialects.get(key)

        if dialect_class is None:
            raise ValueError(
                f"Unsupported SQL dialect: {name}"
            )

        return dialect_class()