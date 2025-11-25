# thalamus/graph/factory.py

from __future__ import annotations
from typing import Literal, Optional, Any

from .interfaces import GraphStore
from .adapters import MemoryGraphStore, ParquetGraph, WeaviateGraphStore


GraphBackend = Literal["memory", "parquet", "weaviate"]


def make_graph_store(
    kind: GraphBackend = "parquet",
    **kwargs: Any,
) -> GraphStore:
    """
    kind:
      - "memory"   -> MemoryGraphStore (in-memory)
      - "parquet"  -> ParquetGraph.from_path(base_dir=...)
      - "weaviate" -> WeaviateGraphStore.connect(url=..., api_key=..., node_class=..., edge_class=...)

      make_graph_store("memory")
      make_graph_store("parquet", base_dir="/path/to/.graph")
      make_graph_store(
          "weaviate",
          url="http://localhost:8080",
          api_key=None,
          node_class="ThGraphNode",
          edge_class="ThGraphEdge",
      )
    """
    if kind == "memory":
        return MemoryGraphStore()

    if kind == "parquet":
        base_dir: Optional[str] = kwargs.get("base_dir")
        return ParquetGraph.from_path(base_dir=base_dir)

    if kind == "weaviate":
        url: str = kwargs["url"]  # обязателен
        api_key: Optional[str] = kwargs.get("api_key")
        node_class: str = kwargs.get("node_class", "ThGraphNode")
        edge_class: str = kwargs.get("edge_class", "ThGraphEdge")
        return WeaviateGraphStore.connect(
            url=url,
            api_key=api_key,
            node_class=node_class,
            edge_class=edge_class,
        )

    raise ValueError(f"Unknown graph backend: {kind!r}")


def make_default_graph_store() -> GraphStore:
    import os

    kind = os.getenv("THALAMUS_GRAPH_BACKEND", "parquet").lower()
    if kind == "memory":
        return make_graph_store("memory")

    if kind == "parquet":
        base_dir = os.getenv("THALAMUS_GRAPH_DIR", ".graph")
        return make_graph_store("parquet", base_dir=base_dir)

    if kind == "weaviate":
        url = os.getenv("THALAMUS_GRAPH_WEAVIATE_URL", "http://localhost:8080")
        api_key = os.getenv("THALAMUS_GRAPH_WEAVIATE_API_KEY") or None
        node_class = os.getenv("THALAMUS_GRAPH_NODE_CLASS", "ThGraphNode")
        edge_class = os.getenv("THALAMUS_GRAPH_EDGE_CLASS", "ThGraphEdge")
        return make_graph_store(
            "weaviate",
            url=url,
            api_key=api_key,
            node_class=node_class,
            edge_class=edge_class,
        )

    raise ValueError(f"Unknown THALAMUS_GRAPH_BACKEND: {kind!r}")
