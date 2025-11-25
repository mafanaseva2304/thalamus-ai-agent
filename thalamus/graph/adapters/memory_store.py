from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, Iterable, Optional, Sequence, List, Tuple
from ..schema import Node, Edge
from ..interfaces import GraphStore, GraphQuery, Step, PathSpec
import os

#TODO: сделать canonize_id внутри в graphquery
#TODO: подумать по поводу проверки только на два типа вершин (("Asset", "Site")??)


def _enforce() -> bool:
    # читать при каждом вызове
    return os.getenv("THALAMUS_GRAPH_ENFORCE") == "1"
try:
    from ..profile import assert_allowed_edge
except Exception:
    def assert_allowed_edge(**_): ...

@dataclass
class MemoryGraphStore(GraphStore, GraphQuery):
    _nodes: Dict[Tuple[str, str], Dict[str, Any]] = field(default_factory=dict)
    _edges: Dict[Tuple[str, str, str, str, str], Dict[str, Any]] = field(default_factory=dict)

    #GraphStore
    def upsert_node(self, node: Node) -> None:
        key = (node.type, node.id)
        props = dict(self._nodes.get(key, {}))
        props.update(node.props or {})
        self._nodes[key] = props

    def upsert_edge(self, edge: Edge) -> None:
        if _enforce():
            assert_allowed_edge(rel=edge.rel, src_type=edge.src_type, dst_type=edge.dst_type, direction="out")
        key = (edge.src_type, edge.src_id, edge.rel, edge.dst_type, edge.dst_id)
        props = dict(self._edges.get(key, {}))
        props.update(edge.props or {})
        self._edges[key] = props

    def bulk_upsert(self, nodes: Sequence[Node], edges: Sequence[Edge]) -> None:
        for n in nodes:
            self.upsert_node(n)
        for e in edges:
            self.upsert_edge(e)

    def iter_nodes(self, type_filter: Optional[str]=None) -> Iterable[Node]:
        for (t, i), props in self._nodes.items():
            if type_filter and t != type_filter:
                continue
            yield Node(t, i, props)

    def iter_edges(self, rel_filter: Optional[str]=None) -> Iterable[Edge]:
        for (st, si, r, dt, di), props in self._edges.items():
            if rel_filter and r != rel_filter:
                continue
            yield Edge(st, si, r, dt, di, props)

    #GraphQuery
    def neighbors(self, src_type: str, rel: str,
                  src_ids: Sequence[str], dst_type: Optional[str]=None,
                  direction: str="out") -> List[str]:
        out: List[str] = []
        src_set = set(src_ids)
        any_type = (dst_type is None) or (dst_type == "*")
        if direction == "out":
            for (st, si, r, dt, di), _ in self._edges.items():
                if st == src_type and r == rel and si in src_set:
                    if any_type or dt == dst_type:
                        out.append(di)
        else:  # "in"
            for (st, si, r, dt, di), _ in self._edges.items():
                if dt == src_type and r == rel and di in src_set:
                    if any_type or st == dst_type:
                        out.append(si)
        return list(dict.fromkeys(out))  # uniq, keep order

    def traverse(self, seed_ids: Sequence[str], path: PathSpec) -> List[str]:
        curr_ids: List[str] = list(seed_ids)
        curr_type: str = path.seed_type

        for step in path.steps:
            # out - от curr_type к dst_type (step.type_filter, если задан)
            # in - от curr_type к src_type (step.type_filter, если задан), но по ребрам в обратную сторону

            next_ids = self.neighbors(
                src_type=curr_type,            # тип, на котором стоим сейчас
                rel=step.rel,
                src_ids=curr_ids,
                dst_type=step.type_filter,     # фильтр на "противоположный" тип
                direction=step.direction,
            )

            # обновить текущий тип: если указан фильтр типа на этом шаге — он и становится новым типом
            if step.type_filter:
                curr_type = step.type_filter
            # если фильтр не задан, тип останется прежним (допускаем смешанные типы)
            curr_ids = list(dict.fromkeys(next_ids))  # uniq, preserve order

        return curr_ids

    def subgraph(self, seed_ids: Sequence[str], seed_type: str, depth: int=1) -> dict:
        nodes = set((seed_type, sid) for sid in seed_ids)
        edges = set()
        frontier = list(nodes)
        for _ in range(max(0, depth)):
            next_frontier = []
            for (st, si, r, dt, di), props in self._edges.items():
                if (st, si) in frontier:
                    nodes.add((dt, di)); edges.add((st, si, r, dt, di))
                    next_frontier.append((dt, di))
                if (dt, di) in frontier:
                    nodes.add((st, si)); edges.add((st, si, r, dt, di))
                    next_frontier.append((st, si))
            frontier = list(set(next_frontier))
        return {
            "nodes": [ {"type": t, "id": i, "props": self._nodes.get((t,i), {})} for (t,i) in nodes ],
            "edges": [ {"src_type": st, "src_id": si, "rel": r, "dst_type": dt, "dst_id": di,
                        "props": self._edges.get((st,si,r,dt,di), {})} for (st,si,r,dt,di) in edges ],
        }
