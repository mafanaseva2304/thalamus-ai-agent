import pytest
from thalamus.graph.adapters import MemoryGraphStore
from thalamus.graph.schema import Node, Edge
from thalamus.graph.interfaces import Step, PathSpec

def make_basic_graph(g: MemoryGraphStore):
    # A1 (Asset) --USES--> M1 (Model) --DESCRIBED_BY--> D1 (Document)
    g.upsert_node(Node("Asset","A1", {"kind":"PAK"}))
    g.upsert_node(Node("Model","M1", {"vendor":"Yoko"}))
    g.upsert_node(Node("Document","D1", {"title":"RU"}))
    g.upsert_edge(Edge("Asset","A1","USES","Model","M1"))
    g.upsert_edge(Edge("Model","M1","DESCRIBED_BY","Document","D1"))

def test_upsert_and_merge_props_memory():
    g = MemoryGraphStore()
    g.upsert_node(Node("Asset","A1", {"k1":1}))
    g.upsert_node(Node("Asset","A1", {"k2":2}))
    nodes = list(g.iter_nodes("Asset"))
    assert len(nodes) == 1
    assert nodes[0].props == {"k1":1, "k2":2}

    g.upsert_edge(Edge("Asset","A1","USES","Model","M1", {"x":1}))
    g.upsert_edge(Edge("Asset","A1","USES","Model","M1", {"y":2}))
    edges = list(g.iter_edges("USES"))
    assert len(edges) == 1
    assert edges[0].props == {"x":1, "y":2}

def test_neighbors_out_in_and_wildcard_memory():
    g = MemoryGraphStore()
    make_basic_graph(g)

    # OUT: Asset -(USES)-> Model
    out_models = g.neighbors("Asset", "USES", ["A1"], dst_type="Model", direction="out")
    assert out_models == ["M1"]

    # IN: Model <-(USES)- Asset
    in_assets = g.neighbors("Model", "USES", ["M1"], dst_type="Asset", direction="in")
    assert in_assets == ["A1"]

    # OUT с вайлдкардом
    out_any = g.neighbors("Asset", "USES", ["A1"], dst_type="*", direction="out")
    assert out_any == ["M1"]

def test_traverse_two_steps_memory():
    g = MemoryGraphStore()
    make_basic_graph(g)

    path = PathSpec(
        seed_type="Asset",
        steps=[Step("USES","out","Model"), Step("DESCRIBED_BY","out","Document")]
    )
    got = g.traverse(["A1"], path)
    assert got == ["D1"]

def test_subgraph_memory_depth_1():
    g = MemoryGraphStore()
    make_basic_graph(g)

    sg = g.subgraph(["A1"], "Asset", depth=1)
    # должны увидеть как минимум A1, M1, плюс ребро USES
    types_ids = {(n["type"], n["id"]) for n in sg["nodes"]}
    assert ("Asset","A1") in types_ids
    assert ("Model","M1") in types_ids
    rels = {(e["src_type"], e["rel"], e["dst_type"]) for e in sg["edges"]}
    assert ("Asset","USES","Model") in rels

def test_bulk_upsert_and_iterators_memory():
    g = MemoryGraphStore()
    nodes = [
        Node("Asset","A1",{}),
        Node("Model","M1",{}),
    ]
    edges = [Edge("Asset","A1","USES","Model","M1",{})]
    g.bulk_upsert(nodes, edges)

    assert [n.id for n in g.iter_nodes("Asset")] == ["A1"]
    assert [e.rel for e in g.iter_edges()] == ["USES"]
