
from abc import ABC, abstractmethod
from sqlglot import exp


class SQLDialect(ABC):

    @property
    @abstractmethod
    def sqlglot_dialect(self) -> str:
        pass

    @abstractmethod
    def quote_identifier(self, identifier: str) -> str:
        pass

    @abstractmethod
    def render_table_name(self, fqn: str) -> str:
        pass

    @abstractmethod
    def resolve_table_parts(self, table: exp.Table) -> dict:
        """
        Convert SQLGlot table identifiers into
        normalized database metadata.
        """
        pass
