
from dataclasses import dataclass, field


from sqlrag.sources.base import ObjectMeta


@dataclass
class JoinEdge:
    """Represents a relationship between two database objects."""

    source_fqn: str
    target_fqn: str
    source_columns: list[str]
    target_columns: list[str]
    inferred: bool = False

    def identity(self):
        forward = (
        self.source_fqn,
        self.target_fqn,
        tuple(self.source_columns),
        tuple(self.target_columns),
    )

        reverse = (
        self.target_fqn,
        self.source_fqn,
        tuple(self.target_columns),
        tuple(self.source_columns),
    )

        return min(forward, reverse)

class SchemaGraph:
    """
    Represents database relationships as a graph.

    Tables and views are nodes.
    Foreign-key relationships are edges.
    """

    def __init__(self, objects: list[ObjectMeta]):
    #"public.customers": customers_metadata,
    # "public.accounts": accounts_metadata,
    # "public.transactions": transactions_metadata
        self.objects = {
            obj.fqn: obj for obj in objects
        }
       #In graph terminology, adjacency means which nodes are directly connected to each other
        self.adjacency: dict[str, list[JoinEdge]] = {
            fqn: [] for fqn in self.objects
        }

        self.edges: list[JoinEdge] = []

        self._build_graph()

    def _build_graph(self):
        for obj in self.objects.values():

            for fk in obj.foreign_keys:

                if fk.ref_fqn not in self.objects:
                    continue

                edge = JoinEdge(
                    source_fqn=obj.fqn,
                    target_fqn=fk.ref_fqn,
                    source_columns=fk.columns,
                    target_columns=fk.ref_columns,
                    inferred=fk.inferred,
                )

                self.edges.append(edge)

                self.adjacency[obj.fqn].append(edge)

                self.adjacency[fk.ref_fqn].append(edge)

    def get_neighbors(self, table_fqn: str) -> list[str]:
        """Return directly connected database objects."""

        neighbors = []

        for edge in self.adjacency.get(table_fqn, []):

            if edge.source_fqn == table_fqn:
                neighbors.append(edge.target_fqn)
            else:
                neighbors.append(edge.source_fqn)

        return neighbors

    def get_edges(self) -> list[JoinEdge]:
        return self.edges
