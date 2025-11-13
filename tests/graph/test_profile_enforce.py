import os
import textwrap
from pathlib import Path
import pytest

from thalamus.graph.adapters import MemoryGraphStore, ParquetGraph
from thalamus.graph.schema import Node, Edge

CORE_YAML = textwrap.dedent("""
nodes: [Asset, Model, Document, Site]
relations:
  - {name: USES,         dir: out, src: Asset,   dst: Model}
  - {name: DESCRIBED_BY, dir: out, src: "*",     dst: Document}
  - {name: LOCATED_AT,   dir: out, src: Asset,   dst: Site}
""")

@pytest.fixture()
def tmp_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    p = tmp_path / "core.yml"
    p.write_text(CORE_YAML, encoding="utf-8")
    monkeypatch.setenv("THALAMUS_GRAPH_PROFILE", str(p))
    monkeypatch.setenv("THALAMUS_GRAPH_ENFORCE", "1")
    yield
    monkeypatch.delenv("THALAMUS_GRAPH_PROFILE", raising=False)
    monkeypatch.delenv("THALAMUS_GRAPH_ENFORCE", raising=False)

def test_memory_enforce_allows(tmp_profile):
    g = MemoryGraphStore()
    g.upsert_node(Node("Asset","A1",{}))
    g.upsert_node(Node("Model","M1",{}))
    g.upsert_node(Node("Document","D1",{}))

    # допустимые связи по профилю
    g.upsert_edge(Edge("Asset","A1","USES","Model","M1"))
    g.upsert_edge(Edge("Model","M1","DESCRIBED_BY","Document","D1"))  # src="*" разрешает

def test_memory_enforce_blocks_invalid(tmp_profile):
    g = MemoryGraphStore()
    g.upsert_node(Node("Asset","A1",{}))
    g.upsert_node(Node("Model","M1",{}))
    with pytest.raises(ValueError):
        # нет отношения Model --USES--> Asset в профиле
        g.upsert_edge(Edge("Model","M1","USES","Asset","A1"))

@pytest.mark.parametrize("store_factory", [
    lambda p: ParquetGraph.from_path(p),
])
def test_parquet_enforce_allows_and_blocks(tmp_profile, tmp_path: Path, store_factory):
    g = store_factory(tmp_path)
    g.upsert_node(Node("Asset","A1",{}))
    g.upsert_node(Node("Model","M1",{}))
    g.upsert_node(Node("Document","D1",{}))

    g.upsert_edge(Edge("Asset","A1","USES","Model","M1"))
    g.upsert_edge(Edge("Model","M1","DESCRIBED_BY","Document","D1"))

    with pytest.raises(ValueError):
        g.upsert_edge(Edge("Document","D1","USES","Model","M1"))  # не разрешено профилем
