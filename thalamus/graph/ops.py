from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any, Optional
from .schema import Node, Edge
from .interfaces import GraphStore
from .ids import canonize_id
from .profile import Profile, get_active_profile

@dataclass(frozen=True)
class IngestMapping:
    # из каких полей meta читаем идентификаторы и полезные свойства
    asset_id: str = "asset_id"
    asset_kind: Optional[str] = "asset_kind"
    site_id: Optional[str] = "site_id"
    site_name: Optional[str] = "site_name"

    model_id: Optional[str] = "model_id"
    model_vendor: Optional[str] = "vendor"
    model_name: Optional[str] = "model_name"

    doc_id: Optional[str] = "doc_id"
    doc_title: Optional[str] = "doc_title"
    doc_lang: Optional[str] = "lang"

    # названия связей (читает профиль или задает явно)
    rel_uses: str = "USES"
    rel_described_by: str = "DESCRIBED_BY"
    rel_located_at: str = "LOCATED_AT"

def _get(meta: Dict[str, Any], key: Optional[str]) -> Optional[Any]:
    return None if not key else meta.get(key)

def upsert_from_ingest_meta(
    meta: Dict[str, Any],
    store: GraphStore,
    mapping: IngestMapping = IngestMapping(),
    profile: Optional[Profile] = None,
) -> None:
    """
    универсальный маппинг ingestion-меты в граф:
      - создает Node(type="Asset"/"Model"/"Document"/"Site") по наличию id-полей
      - вешает ребра:
          Asset --USES--> Model                (если есть оба)
          (Asset|Model) --DESCRIBED_BY--> Doc  (если есть doc)
          Asset --LOCATED_AT--> Site           (если есть site)
    Поля meta/названия связей настраиваются через IngestMapping
    """
    prof = profile or get_active_profile()

    asset_id = _get(meta, mapping.asset_id)
    site_id  = _get(meta, mapping.site_id)

    model_id    = _get(meta, mapping.model_id)
    model_vendor= _get(meta, mapping.model_vendor)
    model_name  = _get(meta, mapping.model_name)

    doc_id   = _get(meta, mapping.doc_id)
    doc_title= _get(meta, mapping.doc_title)
    doc_lang = _get(meta, mapping.doc_lang)

    # узлы
    if asset_id:
        store.upsert_node(Node("Asset", canonize_id(asset_id), {
            "kind": _get(meta, mapping.asset_kind)
        }))
    if site_id:
        store.upsert_node(Node("Site", canonize_id(site_id), {
            "name": _get(meta, mapping.site_name)
        }))
    if model_id:
        store.upsert_node(Node("Model", str(model_id), {
            "vendor": model_vendor,
            "name": model_name,
        }))
    if doc_id:
        store.upsert_node(Node("Document", str(doc_id), {
            "title": doc_title,
            "lang":  doc_lang,
        }))

    # связи (названия из mapping; валидировать профиль, если ENFORCE=1)
    if asset_id and model_id:
        store.upsert_edge(Edge("Asset", canonize_id(asset_id), mapping.rel_uses, "Model", str(model_id)))
    if asset_id and doc_id:
        store.upsert_edge(Edge("Asset", canonize_id(asset_id), mapping.rel_described_by, "Document", str(doc_id)))
    if model_id and doc_id:
        store.upsert_edge(Edge("Model", str(model_id), mapping.rel_described_by, "Document", str(doc_id)))
    if asset_id and site_id:
        store.upsert_edge(Edge("Asset", canonize_id(asset_id), mapping.rel_located_at, "Site", canonize_id(site_id)))

