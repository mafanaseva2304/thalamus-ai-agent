import textwrap
from pathlib import Path
import pytest

from thalamus.graph.adapters import MemoryGraphStore
from thalamus.graph.schema import Node, Edge
from thalamus.graph.queries import documents_for_assets
from thalamus.graph.profile import set_active_profile, Profile

def test_documents_for_assets_via_profile():
    # профиль: обе цепочки разрешены
    prof = Profile.from_dict({
        "nodes": ["Asset","Model","Document"],
        "relations": [
            {"name":"USES","dir":"out","src":"Asset","dst":"Model"},
            {"name":"DESCRIBED_BY","dir":"out","src":"Model","dst":"Document"},
            {"name":"DESCRIBED_BY","dir":"out","src":"Asset","dst":"Document"},
        ]
    })
    set_active_profile(prof)

    g = MemoryGraphStore()
    g.upsert_node(Node("Asset","A1",{}))
    g.upsert_node(Node("Model","M1",{}))
    g.upsert_node(Node("Document","D1",{}))
    g.upsert_node(Node("Document","D2",{}))
    g.upsert_edge(Edge("Asset","A1","USES","Model","M1"))
    g.upsert_edge(Edge("Model","M1","DESCRIBED_BY","Document","D1"))  # через модель
    g.upsert_edge(Edge("Asset","A1","DESCRIBED_BY","Document","D2"))  # прямой документ

    docs = documents_for_assets(g, ["A1"])
    assert docs == ["D1","D2"] or docs == ["D2","D1"]  # порядок не принципиален
