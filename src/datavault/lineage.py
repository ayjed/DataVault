"""Data lineage and transformation graph tracking."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LineageEdge:
    """Directed transformation edge between two dataset nodes."""

    source: str
    target: str
    operation: str


class LineageGraph:
    """In-memory directed acyclic lineage graph for datasets."""

    def __init__(self) -> None:
        self._edges: list[LineageEdge] = []

    def record(self, source: str, target: str, *, operation: str) -> LineageEdge:
        """Record a transformation edge from ``source`` to ``target``."""
        edge = LineageEdge(source=source, target=target, operation=operation)
        self._edges.append(edge)
        return edge

    def upstream(self, node: str) -> list[str]:
        """Return all transitive upstream source nodes for ``node``."""
        visited: list[str] = []
        queue = [e.source for e in self._edges if e.target == node]
        seen: set[str] = set()
        while queue:
            curr = queue.pop(0)
            if curr in seen:
                continue
            seen.add(curr)
            visited.append(curr)
            queue.extend(e.source for e in self._edges if e.target == curr)
        return visited

    def downstream(self, node: str) -> list[str]:
        """Return all transitive downstream target nodes for ``node``."""
        visited: list[str] = []
        queue = [e.target for e in self._edges if e.source == node]
        seen: set[str] = set()
        while queue:
            curr = queue.pop(0)
            if curr in seen:
                continue
            seen.add(curr)
            visited.append(curr)
            queue.extend(e.target for e in self._edges if e.source == curr)
        return visited

    @property
    def edges(self) -> tuple[LineageEdge, ...]:
        """Return all recorded lineage edges."""
        return tuple(self._edges)

    def to_dict(self) -> dict[str, object]:
        """Export the lineage graph as a JSON-serializable dictionary."""
        nodes = sorted({e.source for e in self._edges} | {e.target for e in self._edges})
        return {
            "nodes": nodes,
            "edges": [
                {"source": e.source, "target": e.target, "operation": e.operation}
                for e in self._edges
            ],
        }

    def to_mermaid(self) -> str:
        """Render the lineage graph as a Mermaid ``flowchart LR`` diagram."""
        lines = ["flowchart LR"]
        for edge in self._edges:
            lines.append(f"  {edge.source} -->|{edge.operation}| {edge.target}")
        return "\n".join(lines)
