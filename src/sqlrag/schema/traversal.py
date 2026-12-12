
from collections import deque

from sqlrag.schema.graph import SchemaGraph
from sqlrag.schema.graph import JoinEdge


def find_join_path(
    graph: SchemaGraph,
    source_fqn: str,
    target_fqn: str,
) -> list[JoinEdge] | None:
    """
    Find the shortest join path between two database objects
    using Breadth-First Search.
    """

    if source_fqn not in graph.objects:
        return None

    if target_fqn not in graph.objects:
        return None

    if source_fqn == target_fqn:
        return []

    queue = deque()

    visited = {source_fqn}

    queue.append((source_fqn, []))

    while queue:

        current_node, path = queue.popleft()

        for edge in graph.adjacency[current_node]:

            if edge.source_fqn == current_node:
                neighbor = edge.target_fqn
            else:
                neighbor = edge.source_fqn

            if neighbor in visited:
                continue

            new_path = path + [edge]

            if neighbor == target_fqn:
                return new_path

            visited.add(neighbor)

            queue.append((neighbor, new_path))

    return None
