from dataclasses import dataclass
from typing import Optional, Sequence, Iterable, Protocol, List
from .schema import Node, Edge

@dataclass(frozen=True)
class Step:
    rel: str
    direction: str            # "out" | "in"
    type_filter: Optional[str] = None

@dataclass(frozen=True)
class PathSpec:
    seed_type: str
    steps: Sequence[Step]

class GraphStore(Protocol):
    def upsert_node(self, node: Node) -> None: ...
    def upsert_edge(self, edge: Edge) -> None: ...
    def bulk_upsert(self, nodes: Sequence[Node], edges: Sequence[Edge]) -> None: ...
    def iter_nodes(self, type_filter: Optional[str]=None) -> Iterable[Node]: ...
    def iter_edges(self, rel_filter: Optional[str]=None) -> Iterable[Edge]: ...

class GraphQuery(Protocol):
    def neighbors(self, src_type: str, rel: str,
                  src_ids: Sequence[str], dst_type: Optional[str]=None,
                  direction: str="out") -> List[str]: ...
    def traverse(self, seed_ids: Sequence[str], path: PathSpec) -> List[str]: ...
    def subgraph(self, seed_ids: Sequence[str], seed_type: str, depth: int=1) -> dict: ...
