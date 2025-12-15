from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, List
from pathlib import Path
import json
import pandas as pd

try:
    from filelock import FileLock
except Exception:
    class FileLock:  # type: ignore
        def __init__(self, *_args, **_kwargs): ...
        def __enter__(self): return self
        def __exit__(self, *args): return False

from ..schema import Node, Edge
from ..interfaces import GraphStore, GraphQuery, Step, PathSpec
from ..ids import canonize_id
import os

#TODO: сделать canonize_id внутри в graphquery
#TODO: подумать по поводу проверки только на два типа вершин (("Asset", "Site")??)


def _enforce() -> bool:
    # читает при каждом вызове
    return os.getenv("THALAMUS_GRAPH_ENFORCE") == "1"
try:
    from ..profile import assert_allowed_edge
except Exception:
    def assert_allowed_edge(**_): ...

NODES_FILE = "nodes.parquet"
EDGES_FILE = "edges.parquet"

@dataclass
class ParquetGraph(GraphStore, GraphQuery):
    graph_dir: Path

    @classmethod
    def from_path(cls, base_dir: str | None = None) -> "ParquetGraph":
        d = Path(base_dir or ".graph")
        d.mkdir(parents=True, exist_ok=True)
        return cls(graph_dir=d)

    #internals
    def _nodes_path(self) -> Path: return self.graph_dir / NODES_FILE
    def _edges_path(self) -> Path: return self.graph_dir / EDGES_FILE
    def _nodes_lock(self) -> Path: return self.graph_dir / (NODES_FILE + ".lock")
    def _edges_lock(self) -> Path: return self.graph_dir / (EDGES_FILE + ".lock")

    def _empty_nodes(self) -> pd.DataFrame:
        return pd.DataFrame(columns=["type","id","props_json"])

    def _empty_edges(self) -> pd.DataFrame:
        return pd.DataFrame(columns=["src_type","src_id","rel","dst_type","dst_id","props_json"])

    def _load_nodes(self) -> pd.DataFrame:
        p = self._nodes_path()
        if p.exists():
            return pd.read_parquet(p)
        return self._empty_nodes()

    def _load_edges(self) -> pd.DataFrame:
        p = self._edges_path()
        if p.exists():
            return pd.read_parquet(p)
        return self._empty_edges()

    def _save_nodes(self, df: pd.DataFrame) -> None:
        with FileLock(str(self._nodes_lock())):
            df.to_parquet(self._nodes_path(), index=False)

    def _save_edges(self, df: pd.DataFrame) -> None:
        with FileLock(str(self._edges_lock())):
            df.to_parquet(self._edges_path(), index=False)

    #GraphStore
    def upsert_node(self, node: Node) -> None:
        ntype = node.type
        nid   = canonize_id(node.id) if ntype in ("Asset","Site") else node.id
        nodes = self._load_nodes()
        props_json = json.dumps(node.props or {}, ensure_ascii=False)
        mask = (nodes["type"] == ntype) & (nodes["id"] == nid)
        if mask.any():
            idx = nodes[mask].index[0]
            try:
                old = json.loads(nodes.at[idx, "props_json"] or "{}")
            except Exception:
                old = {}
            old.update(node.props or {})
            nodes.at[idx, "props_json"] = json.dumps(old, ensure_ascii=False)
        else:
            nodes = pd.concat([nodes, pd.DataFrame([{
                "type": ntype, "id": nid, "props_json": props_json
            }])], ignore_index=True)
        self._save_nodes(nodes)

    def upsert_edge(self, edge: Edge) -> None:
        if _enforce():
            assert_allowed_edge(
                rel=edge.rel,
                src_type=edge.src_type,
                dst_type=edge.dst_type,
                direction="out",
            )
        
        st = edge.src_type
        si = canonize_id(edge.src_id) if st in ("Asset","Site") else edge.src_id
        dt = edge.dst_type
        di = canonize_id(edge.dst_id) if dt in ("Asset","Site") else edge.dst_id

        edges = self._load_edges()
        props_json = json.dumps(edge.props or {}, ensure_ascii=False)
        mask = (
            (edges["src_type"] == st) & (edges["src_id"] == si) &
            (edges["rel"] == edge.rel) &
            (edges["dst_type"] == dt) & (edges["dst_id"] == di)
        )
        if mask.any():
            idx = edges[mask].index[0]
            try:
                old = json.loads(edges.at[idx, "props_json"] or "{}")
            except Exception:
                old = {}
            old.update(edge.props or {})
            edges.at[idx, "props_json"] = json.dumps(old, ensure_ascii=False)
        else:
            edges = pd.concat([edges, pd.DataFrame([{
                "src_type": st, "src_id": si,
                "rel": edge.rel,
                "dst_type": dt, "dst_id": di,
                "props_json": props_json
            }])], ignore_index=True)
        self._save_edges(edges)

    def bulk_upsert(self, nodes: Sequence[Node], edges: Sequence[Edge]) -> None:
        #TODO: пока прост через последовательный upsert; для больших объемов лучше оптимизировать
        for n in nodes:
            self.upsert_node(n)
        for e in edges:
            self.upsert_edge(e)

    def iter_nodes(self, type_filter: Optional[str]=None) -> Iterable[Node]:
        df = self._load_nodes()
        if type_filter:
            df = df[df["type"] == type_filter]
        for _, row in df.iterrows():
            props = {}
            try:
                props = json.loads(row["props_json"] or "{}")
            except Exception:
                pass
            yield Node(type=row["type"], id=row["id"], props=props)

    def iter_edges(self, rel_filter: Optional[str]=None) -> Iterable[Edge]:
        df = self._load_edges()
        if rel_filter:
            df = df[df["rel"] == rel_filter]
        for _, row in df.iterrows():
            props = {}
            try:
                props = json.loads(row["props_json"] or "{}")
            except Exception:
                pass
            yield Edge(
                src_type=row["src_type"], src_id=row["src_id"],
                rel=row["rel"],
                dst_type=row["dst_type"], dst_id=row["dst_id"],
                props=props
            )

    #GraphQuery
    def neighbors(self, src_type: str, rel: str,
                src_ids: Sequence[str], dst_type: Optional[str]=None,
                direction: str="out") -> List[str]:
        edges = self._load_edges()
        src_ids = list(src_ids)

        if direction == "out":
            mask = (edges["src_type"] == src_type) & (edges["rel"] == rel) & (edges["src_id"].isin(src_ids))
            if dst_type and dst_type != "*":
                mask &= (edges["dst_type"] == dst_type)
            vals = list(edges.loc[mask, "dst_id"].astype(str).values)
        else:
            mask = (edges["dst_type"] == src_type) & (edges["rel"] == rel) & (edges["dst_id"].isin(src_ids))
            if dst_type and dst_type != "*":
                mask &= (edges["src_type"] == dst_type)
            vals = list(edges.loc[mask, "src_id"].astype(str).values)

        seen, out = set(), []
        for v in vals:
            if v not in seen:
                seen.add(v)
                out.append(v)
        return out

    def traverse(self, seed_ids: Sequence[str], path: PathSpec) -> List[str]:
        curr_ids: List[str] = list(seed_ids)
        curr_type: str = path.seed_type

        for step in path.steps:
            curr_ids = self.neighbors(
                src_type=curr_type,
                rel=step.rel,
                src_ids=curr_ids,
                dst_type=step.type_filter,
                direction=step.direction,
            )
            if step.type_filter:
                curr_type = step.type_filter

        return curr_ids

    def subgraph(self, seed_ids: Sequence[str], seed_type: str, depth: int=1) -> dict:
        nodes_df = self._load_nodes()
        edges_df = self._load_edges()
        # сбор подграфа простым расширением "в обе стороны"
        frontier = {(seed_type, sid) for sid in seed_ids}
        all_nodes = set(frontier)
        all_edges = set()
        for _ in range(max(0, depth)):
            new_nodes = set()
            for _, e in edges_df.iterrows():
                st, si, r, dt, di = e["src_type"], e["src_id"], e["rel"], e["dst_type"], e["dst_id"]
                if (st, si) in frontier:
                    all_edges.add((st, si, r, dt, di))
                    new_nodes.add((dt, di))
                if (dt, di) in frontier:
                    all_edges.add((st, si, r, dt, di))
                    new_nodes.add((st, si))
            frontier = new_nodes - all_nodes
            all_nodes |= new_nodes

        def props_of(t, i):
            row = nodes_df[(nodes_df["type"] == t) & (nodes_df["id"] == i)]
            if row.empty: return {}
            try:
                return json.loads(row.iloc[0]["props_json"] or "{}")
            except Exception:
                return {}

        return {
            "nodes": [ {"type": t, "id": i, "props": props_of(t,i)} for (t,i) in sorted(all_nodes) ],
            "edges": [ {"src_type": st, "src_id": si, "rel": r, "dst_type": dt, "dst_id": di,
                        "props": {}} for (st,si,r,dt,di) in sorted(all_edges) ],
        }
