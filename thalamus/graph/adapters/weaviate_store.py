from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, List, Dict, Any
import json
import os
from urllib.parse import urlparse

import weaviate
from weaviate.classes.init import Auth
from weaviate.classes.config import Property, DataType, Configure
from weaviate.classes.query import Filter as WvFilter

from ..schema import Node, Edge
from ..interfaces import GraphStore, GraphQuery, PathSpec, Step
from ..ids import canonize_id
from ..profile import assert_allowed_edge

#TODO: сделать canonize_id внутри в graphquery
#TODO: подумать по поводу проверки только на два типа вершин (("Asset", "Site")??)

def _parse_url(url: str):
    """URL -> (host, http_port, secure)"""
    u = urlparse(url)
    host = u.hostname or "localhost"
    port = u.port or (443 if u.scheme == "https" else 8080)
    secure = (u.scheme == "https")
    return host, port, secure


def _enforce() -> bool:
    return os.getenv("THALAMUS_GRAPH_ENFORCE") == "1"

_MAX_FETCH = int(os.getenv("THALAMUS_GRAPH_MAX_FETCH", "10000"))


@dataclass
class WeaviateGraphStore(GraphStore, GraphQuery):
    """
    адаптер графа поверх Weaviate v4
      - node_class:  коллекция узлов
        поля: type (TEXT), id (TEXT), props_json (TEXT)

      - edge_class:  коллекция ребер
        поля: src_type, src_id, rel, dst_type, dst_id, props_json (TEXT)

    векторизация отключена (vectorizer = none)
    """
    client: weaviate.WeaviateClient
    node_class: str = "ThGraphNode"
    edge_class: str = "ThGraphEdge"

    @classmethod
    def connect(
        cls,
        url: str,
        api_key: Optional[str] = None,
        node_class: str = "ThGraphNode",
        edge_class: str = "ThGraphEdge",
    ) -> "WeaviateGraphStore":
        """
        url:
          - "local"              -> weaviate.connect_to_local()
          - "http://host:8080"   -> weaviate.connect_to_custom(..., grpc_port=50051, ...)
          - "https://host"       -> аналогично, с secure=True
        """
        if url == "local":
            client = weaviate.connect_to_local()
        else:
            http_host, http_port, http_secure = _parse_url(url)
            # стандартные порты для gRPC
            grpc_host = http_host
            grpc_port = 50051
            grpc_secure = http_secure
            
            client = weaviate.connect_to_custom(
                http_host=http_host,
                http_port=http_port,
                http_secure=http_secure,
                grpc_host=grpc_host,
                grpc_port=grpc_port,
                grpc_secure=grpc_secure,
                auth_credentials=Auth.api_key(api_key) if api_key else None,
            )

        store = cls(client=client, node_class=node_class, edge_class=edge_class)
        store._ensure_schema()
        return store

    def _nodes_coll(self):
        return self.client.collections.get(self.node_class)

    def _edges_coll(self):
        return self.client.collections.get(self.edge_class)

    def _ensure_schema(self) -> None:
        """создать коллекции node_class и edge_class, если их еще нет"""
        raw = self.client.collections.list_all()
        # в разных версиях клиента list_all() может вернуть либо список строк,
        # либо объектов с полем .name — нормалиовать к списку имен
        existing: List[str] = []
        for c in raw:
            name = getattr(c, "name", None) or str(c)
            existing.append(name)

        if self.node_class not in existing:
            self.client.collections.create(
                name=self.node_class,
                properties=[
                    Property(name="type", data_type=DataType.TEXT),
                    Property(name="node_id", data_type=DataType.TEXT),
                    Property(name="props_json", data_type=DataType.TEXT),
                ],
                vectorizer_config=Configure.Vectorizer.none(),
            )

        if self.edge_class not in existing:
            self.client.collections.create(
                name=self.edge_class,
                properties=[
                    Property(name="src_type", data_type=DataType.TEXT),
                    Property(name="src_id", data_type=DataType.TEXT),
                    Property(name="rel", data_type=DataType.TEXT),
                    Property(name="dst_type", data_type=DataType.TEXT),
                    Property(name="dst_id", data_type=DataType.TEXT),
                    Property(name="props_json", data_type=DataType.TEXT),
                ],
                vectorizer_config=Configure.Vectorizer.none(),
            )

    #GraphStore
    def upsert_node(self, node: Node) -> None:
        coll = self._nodes_coll()

        ntype = node.type
        nid = canonize_id(node.id) if ntype in ("Asset", "Site") else str(node.id)
        new_props = node.props or {}

        flt = (
            WvFilter.by_property("type").equal(ntype)
            & WvFilter.by_property("node_id").equal(nid)
        )

        res = coll.query.fetch_objects(filters=flt, limit=1)
        if res.objects:
            o = res.objects[0]
            try:
                old = json.loads(o.properties.get("props_json") or "{}")
            except Exception:
                old = {}
            old.update(new_props)
            coll.data.update(
                uuid=o.uuid,
                properties={
                    "props_json": json.dumps(old, ensure_ascii=False),
                },
            )
        else:
            coll.data.insert(
                properties={
                    "type": ntype,
                    "node_id": nid,
                    "props_json": json.dumps(new_props, ensure_ascii=False),
                }
            )

    def upsert_edge(self, edge: Edge) -> None:
        if _enforce():
            assert_allowed_edge(
                rel=edge.rel,
                src_type=edge.src_type,
                dst_type=edge.dst_type,
                direction="out",
            )

        coll = self._edges_coll()

        st = edge.src_type
        si = canonize_id(edge.src_id) if st in ("Asset", "Site") else str(edge.src_id)
        dt = edge.dst_type
        di = canonize_id(edge.dst_id) if dt in ("Asset", "Site") else str(edge.dst_id)

        new_props = edge.props or {}

        flt = (
            WvFilter.by_property("src_type").equal(st)
            & WvFilter.by_property("src_id").equal(si)
            & WvFilter.by_property("rel").equal(edge.rel)
            & WvFilter.by_property("dst_type").equal(dt)
            & WvFilter.by_property("dst_id").equal(di)
        )

        res = coll.query.fetch_objects(filters=flt, limit=1)
        if res.objects:
            o = res.objects[0]
            try:
                old = json.loads(o.properties.get("props_json") or "{}")
            except Exception:
                old = {}
            old.update(new_props)
            coll.data.update(
                uuid=o.uuid,
                properties={
                    "props_json": json.dumps(old, ensure_ascii=False),
                },
            )
        else:
            coll.data.insert(
                properties={
                    "src_type": st,
                    "src_id": si,
                    "rel": edge.rel,
                    "dst_type": dt,
                    "dst_id": di,
                    "props_json": json.dumps(new_props, ensure_ascii=False),
                }
            )

    def bulk_upsert(self, nodes: Sequence[Node], edges: Sequence[Edge]) -> None:
        # TODO: оптимизировать через batch API Weaviate
        for n in nodes:
            self.upsert_node(n)
        for e in edges:
            self.upsert_edge(e)

    def iter_nodes(self, type_filter: Optional[str] = None) -> Iterable[Node]:
        """ одним запросом забираем все узлы (до limit)
        TODO: сделать постранично (offset/after), если граф сильно вырастет
        """
        coll = self._nodes_coll()
        flt = None
        if type_filter:
            flt = WvFilter.by_property("type").equal(type_filter)

        # пока без постраничной выборки — одна страница до _MAX_FETCH
        res = coll.query.fetch_objects(filters=flt, limit=_MAX_FETCH)

        for o in res.objects or []:
            props_raw = o.properties.get("props_json") or "{}"
            try:
                props = json.loads(props_raw)
            except Exception:
                props = {}
            yield Node(
                type=o.properties.get("type") or "",
                id=o.properties.get("node_id") or "",
                props=props,
            )

    def iter_edges(self, rel_filter: Optional[str] = None) -> Iterable[Edge]:
        coll = self._edges_coll()
        flt = None
        if rel_filter:
            flt = WvFilter.by_property("rel").equal(rel_filter)

        res = coll.query.fetch_objects(filters=flt, limit=_MAX_FETCH)

        for o in res.objects or []:
            props_raw = o.properties.get("props_json") or "{}"
            try:
                props = json.loads(props_raw)
            except Exception:
                props = {}
            yield Edge(
                src_type=o.properties.get("src_type") or "",
                src_id=o.properties.get("src_id") or "",
                rel=o.properties.get("rel") or "",
                dst_type=o.properties.get("dst_type") or "",
                dst_id=o.properties.get("dst_id") or "",
                props=props,
            )
    
    #GraphQuery
    def neighbors(self, src_type: str, rel: str,
        src_ids: Sequence[str], dst_type: Optional[str] = None,
        direction: str = "out") -> List[str]:
        src_ids = list(src_ids)
        if not src_ids:
            return []

        all_edges = list(self.iter_edges(rel_filter=rel))

        vals: List[str] = []
        if direction == "out":
            for e in all_edges:
                if e.src_type != src_type:
                    continue
                if e.src_id not in src_ids:
                    continue
                if dst_type and dst_type != "*" and e.dst_type != dst_type:
                    continue
                vals.append(str(e.dst_id))
        else:
            # "in": идем от dst к src
            for e in all_edges:
                if e.dst_type != src_type:
                    continue
                if e.dst_id not in src_ids:
                    continue
                if dst_type and dst_type != "*" and e.src_type != dst_type:
                    continue
                vals.append(str(e.src_id))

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

    def subgraph(self, seed_ids: Sequence[str], seed_type: str, depth: int = 1) -> dict:
        all_edges = list(self.iter_edges(rel_filter=None))

        # индекс узлов по (type, id) -> props
        nodes_index: Dict[tuple, Dict[str, Any]] = {}
        for n in self.iter_nodes():
            nodes_index[(n.type, n.id)] = n.props or {}

        frontier = {(seed_type, sid) for sid in seed_ids}
        all_nodes = set(frontier)
        all_edges_set = set()

        for _ in range(max(0, depth)):
            new_nodes = set()
            for e in all_edges:
                st, si, r, dt, di = e.src_type, e.src_id, e.rel, e.dst_type, e.dst_id
                if (st, si) in frontier:
                    all_edges_set.add((st, si, r, dt, di))
                    new_nodes.add((dt, di))
                if (dt, di) in frontier:
                    all_edges_set.add((st, si, r, dt, di))
                    new_nodes.add((st, si))
            frontier = new_nodes - all_nodes
            all_nodes |= new_nodes

        def props_of(t: str, i: str) -> Dict[str, Any]:
            return nodes_index.get((t, i), {})

        return {
            "nodes": [
                {"type": t, "id": i, "props": props_of(t, i)}
                for (t, i) in sorted(all_nodes)
            ],
            "edges": [
                {
                    "src_type": st,
                    "src_id": si,
                    "rel": r,
                    "dst_type": dt,
                    "dst_id": di,
                    "props": {},
                }
                for (st, si, r, dt, di) in sorted(all_edges_set)
            ],
        }
