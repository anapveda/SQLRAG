
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ColumnMeta:
    """Represents a database column."""

    name: str
    data_type: str
    nullable: bool = True
    comment: Optional[str] = None


@dataclass
class IndexMeta:
    """Represents a database index."""

    name: str
    columns: List[str]
    unique: bool = False


@dataclass
class ForeignKeyMeta:
    """Represents a relationship between database tables."""

    columns: List[str]
    ref_fqn: str
    ref_columns: List[str]
    inferred: bool = False


@dataclass
class ObjectMeta:
    """Represents a database table, view or stored routine."""

    database: str
    schema: str
    name: str
    object_type: str

    columns: List[ColumnMeta] = field(default_factory=list)
    comment: Optional[str] = None
    ddl: Optional[str] = None

    sources: List[str] = field(default_factory=list)
    targets: List[str] = field(default_factory=list)

    primary_key: List[str] = field(default_factory=list)
    foreign_keys: List[ForeignKeyMeta] = field(default_factory=list)
    indexes: List[IndexMeta] = field(default_factory=list)

    @property
    def fqn(self) -> str:
        """Return the fully qualified object name."""
        return f"{self.database}.{self.schema}.{self.name}"
