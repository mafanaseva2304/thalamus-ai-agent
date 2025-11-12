from typing import Dict, Any
from .schema import Node, Edge
from .interfaces import GraphStore
from .ids import canonize_id

def upsert_from_ingest_meta(meta: Dict[str, Any], store: GraphStore, profile: str="core") -> None:
    """универсальное правило:
    - если meta содержит entity типа 'Asset'/'Model'/'Document'/'Site' -> создать соответсвующую Node
    - связи формируем по ключам:
        - Asset --USES--> Model    если meta["uses_model_id"]
        - (Asset|Model) --DESCRIBED_BY--> Document  если meta["doc_id"]
        - Asset --LOCATED_AT--> Site если meta["site_id"]
    * конкретные ключи маппятся в профиле или настройках проекта
    """
    # пример без профиля
    asset_id = meta.get("asset_id")
    model_id = meta.get("model_id")
    doc_id   = meta.get("doc_id")
    site_id  = meta.get("site_id")

    if asset_id:
        store.upsert_node(Node("Asset", canonize_id(asset_id), {"kind": meta.get("asset_kind")}))
    if model_id:
        store.upsert_node(Node("Model", model_id, {"vendor": meta.get("vendor"), "name": meta.get("model_name")}))
    if doc_id:
        store.upsert_node(Node("Document", doc_id, {"title": meta.get("doc_title"), "lang": meta.get("lang")}))    
    if site_id:
        store.upsert_node(Node("Site", canonize_id(site_id), {"name": meta.get("site_name")}))

    if asset_id and model_id:
        store.upsert_edge(Edge("Asset", canonize_id(asset_id), "USES", "Model", model_id))
    if asset_id and doc_id:
        store.upsert_edge(Edge("Asset", canonize_id(asset_id), "DESCRIBED_BY", "Document", doc_id))
    if model_id and doc_id:
        store.upsert_edge(Edge("Model", model_id, "DESCRIBED_BY", "Document", doc_id))
    if asset_id and site_id:
        store.upsert_edge(Edge("Asset", canonize_id(asset_id), "LOCATED_AT", "Site", canonize_id(site_id)))
