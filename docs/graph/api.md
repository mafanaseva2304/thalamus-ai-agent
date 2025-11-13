# API

## Дата-классы и DSL
```python
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, Sequence, Iterable, List

@dataclass(frozen=True)
class Node:
    type: str        # "Asset" | "Model" | "Document" | "Site" | ...
    id: str          # строковый идентификатор (проекты могут канонизировать)
    props: Dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class Edge:
    src_type: str
    src_id: str
    rel: str         # "USES" | "DESCRIBED_BY" | "PART_OF" | ...
    dst_type: str
    dst_id: str
    props: Dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class Step:
    rel: str                 # имя отношения
    direction: str           # "out" или "in"
    type_filter: Optional[str] = None  # фильтр типа противоположной вершины или "*" | None

@dataclass(frozen=True)
class PathSpec:
    seed_type: str           # начальный тип вершины в пути
    steps: Sequence[Step]
```

## Интерфейсы

```python
class GraphStore:
    def upsert_node(self, node: Node) -> None: ...
    def upsert_edge(self, edge: Edge) -> None: ...
    def bulk_upsert(self, nodes: Sequence[Node], edges: Sequence[Edge]) -> None: ...
    def iter_nodes(self, type_filter: Optional[str]=None) -> Iterable[Node]: ...
    def iter_edges(self, rel_filter: Optional[str]=None) -> Iterable[Edge]: ...

class GraphQuery:
    def neighbors(self, src_type: str, rel: str,
                  src_ids: Sequence[str], dst_type: Optional[str]=None,
                  direction: str="out") -> List[str]: ...
    def traverse(self, seed_ids: Sequence[str], path: PathSpec) -> List[str]: ...
    def subgraph(self, seed_ids: Sequence[str], seed_type: str, depth: int=1) -> dict: ...
```

## Адаптеры
```python
from thalamus.graph.adapters import MemoryGraphStore, ParquetGraph
```
* MemoryGraphStore — in-memory, без зависимостей;
* ParquetGraph — pandas + pyarrow (или fastparquet), опционально filelock для безопасной записи

## Профили
```python
from thalamus.graph.profile import (
  Profile, load_profile_from_path, load_core_profile,
  set_active_profile, get_active_profile, assert_allowed_edge
)
# ENV:
# THALAMUS_GRAPH_PROFILE=/path/to/your.yml   — использовать кастомный профиль
# THALAMUS_GRAPH_ENFORCE=1                   — включить проверку ребер на соответствие профилю
```

## Канонизация ID
```python
from thalamus.graph.ids import canonize_id, set_canon_strategy
# По умолчанию для Asset/Site: UPPER + [A-Z0-9]
# задать свою стратегию:
# set_canon_strategy(lambda s: s.strip().lower())
```

## High-level ops и queries
```python
from thalamus.graph.ops import upsert_from_ingest_meta, IngestMapping
from thalamus.graph.queries import documents_for_assets, make_documents_path_for_assets
```
* upsert_from_ingest_meta(meta, store, mapping=IngestMapping(), profile=None) — универсальный маппинг ingestion-меты в граф
* documents_for_assets(q, asset_ids, prof=None) — вернуть документы по допустимым профилем путям
* make_documents_path_for_assets(prof=None) — сгенерировать PathSpec-ы на основе активного профиля

