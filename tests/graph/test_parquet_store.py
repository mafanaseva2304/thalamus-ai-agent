import pytest
pytest.importorskip("pyarrow")  # пропускаем, если нет pyarrow
from pathlib import Path

from thalamus.graph.adapters import ParquetGraph
from thalamus.graph.schema import Node, Edge
from thalamus.graph.interfaces import Step, PathSpec

def test_parquet_upsert_merge_and_canonize(tmp_path: Path):
    g = ParquetGraph.from_path(tmp_path)

    # Asset/Site id канонизируются (upper A-Z0-9)
    g.upsert_node(Node("Asset","gfu2_pak-01", {"k1":1}))
    g.upsert_node(Node("Asset","GFU2_PAK01", {"k2":2}))  # мердж в тот же узел после канонизации
    assets = list(g.iter_nodes("Asset"))
    assert len(assets) == 1
    assert assets[0].id == "GFU2PAK01"  # дефисы/нижние подчёркивания выкинуты
    assert assets[0].props == {"k1":1, "k2":2}

    # Model/Document не канонизируются (оставляем как есть)
    g.upsert_node(Node("Model","m-1", {}))
    g.upsert_node(Node("Document","doc#1", {}))
    models = list(g.iter_nodes("Model"))
    docs = list(g.iter_nodes("Document"))
    assert models[0].id == "m-1"
    assert docs[0].id == "doc#1"

def test_parquet_neighbors_and_traverse(tmp_path: Path):
    g = ParquetGraph.from_path(tmp_path)

    # A1 --USES--> M1 --DESCRIBED_BY--> D1
    g.upsert_node(Node("Asset","A1", {}))
    g.upsert_node(Node("Model","M1", {}))
    g.upsert_node(Node("Document","D1", {}))
    g.upsert_edge(Edge("Asset","A1","USES","Model","M1"))
    g.upsert_edge(Edge("Model","M1","DESCRIBED_BY","Document","D1"))

    out_models = g.neighbors("Asset","USES",["A1"], dst_type="Model", direction="out")
    assert out_models == ["M1"]

    in_assets = g.neighbors("Model","USES",["M1"], dst_type="Asset", direction="in")
    assert in_assets == ["A1"]

    # вайлдкард
    any_out = g.neighbors("Asset","USES",["A1"], dst_type="*", direction="out")
    assert any_out == ["M1"]

    path = PathSpec("Asset", [Step("USES","out","Model"), Step("DESCRIBED_BY","out","Document")])
    assert g.traverse(["A1"], path) == ["D1"]

def test_parquet_subgraph(tmp_path: Path):
    g = ParquetGraph.from_path(tmp_path)
    g.upsert_node(Node("Asset","A1", {}))
    g.upsert_node(Node("Model","M1", {}))
    g.upsert_node(Node("Document","D1", {}))
    g.upsert_edge(Edge("Asset","A1","USES","Model","M1"))
    g.upsert_edge(Edge("Model","M1","DESCRIBED_BY","Document","D1"))

    sg = g.subgraph(["A1"], "Asset", depth=2)
    types_ids = {(n["type"], n["id"]) for n in sg["nodes"]}
    assert ("Asset","A1") in types_ids and ("Model","M1") in types_ids and ("Document","D1") in types_ids
