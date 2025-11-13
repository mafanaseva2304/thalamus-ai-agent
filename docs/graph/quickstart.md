# Быстрый старт

## In-memory (тесты/прототипы)

```python
from thalamus.graph.adapters import MemoryGraphStore
from thalamus.graph.schema import Node, Edge
from thalamus.graph.interfaces import Step, PathSpec

g = MemoryGraphStore()
g.upsert_node(Node("Asset","A1", {"kind":"PAK"}))
g.upsert_node(Node("Model","M1", {"vendor":"Yoko"}))
g.upsert_node(Node("Document","D1", {"title":"Manual"}))
g.upsert_edge(Edge("Asset","A1","USES","Model","M1"))
g.upsert_edge(Edge("Model","M1","DESCRIBED_BY","Document","D1"))

path = PathSpec("Asset", [Step("USES","out","Model"), Step("DESCRIBED_BY","out","Document")])
print(g.traverse(["A1"], path))   # ["D1"]
```

## Parquet (локальная/CI-персистентность)
```python
from pathlib import Path
from thalamus.graph.adapters import ParquetGraph
g = ParquetGraph.from_path(".graph")   # создаст nodes.parquet / edges.parquet
```

## Подключить профиль и строгую проверку
```bash
export THALAMUS_GRAPH_PROFILE=docs/graph/refinery.yml
export THALAMUS_GRAPH_ENFORCE=1
```


## Маппинг ingestion-меты в граф
```python
from thalamus.graph.adapters import MemoryGraphStore
from thalamus.graph.ops import upsert_from_ingest_meta, IngestMapping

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
  asset_id="pak_id", asset_kind="pak_kind",
  model_id="device_model_id",
  doc_id="doc_id", doc_title="doc_title", doc_lang="lang",
  site_id="installation_id", site_name="installation_name",
  rel_uses="USES", rel_described_by="DESCRIBED_BY", rel_located_at="LOCATED_AT",
)
g = MemoryGraphStore()
upsert_from_ingest_meta(meta, g, mapping=mapping)
```

## Генерация путей из профиля
```python
from thalamus.graph.queries import documents_for_assets
docs = documents_for_assets(g, ["GFU2PAK01"])
print(docs)  # ["DOC123", ...] в зависимости от ребер
```
