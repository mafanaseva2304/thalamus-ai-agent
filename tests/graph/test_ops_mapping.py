from thalamus.graph.adapters import MemoryGraphStore
from thalamus.graph.ops import upsert_from_ingest_meta, IngestMapping

def test_upsert_from_ingest_meta_mapping():
    g = MemoryGraphStore()
    meta = {
        "pak_id": "gfu2_pak-01",
        "pak_kind": "PAK",
        "device_model_id": "ANLZ5001",
        "vendor": "YOKO",
        "model_name": "GC-100",
        "doc_id": "DOC123",
        "doc_title": "Manual RU",
        "lang": "ru",
        "installation_id": "gfu2",
        "installation_name": "ГФУ-2",
    }
    mapping = IngestMapping(
        asset_id="pak_id",
        asset_kind="pak_kind",
        model_id="device_model_id",
        doc_id="doc_id",
        doc_title="doc_title",
        doc_lang="lang",
        site_id="installation_id",
        site_name="installation_name",
        rel_uses="USES",
        rel_described_by="DESCRIBED_BY",
        rel_located_at="LOCATED_AT",
    )
    upsert_from_ingest_meta(meta, g, mapping=mapping)

    assets = list(g.iter_nodes("Asset"))
    assert len(assets) == 1
    # канонизация A-Z0-9
    assert assets[0].id == "GFU2PAK01"

    models = list(g.iter_nodes("Model"))
    docs = list(g.iter_nodes("Document"))
    sites = list(g.iter_nodes("Site"))
    assert models and docs and sites

    uses = [e for e in g.iter_edges("USES")]
    described = [e for e in g.iter_edges("DESCRIBED_BY")]
    located = [e for e in g.iter_edges("LOCATED_AT")]
    assert uses and described and located
