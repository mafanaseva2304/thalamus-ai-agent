# API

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
* MemoryGraphStore — in-memory, без зависимостей
* ParquetGraph — pandas + pyarrow|fastparquet, опционально filelock для безопасной записи

## High-level ops
* thalamus.graph.ops.upsert_from_ingest_meta(meta, store) — маппинг ingestion-меты в универсальные сущности/связи (настраивается проектом)

