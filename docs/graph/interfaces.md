# Интерфейсы GraphStore и GraphQuery

Модуль: `thalamus.graph.interfaces`

## Step

```python
@dataclass(frozen=True)
class Step:
    rel: str
    direction: str            # "out" | "in"
    type_filter: Optional[str] = None
```

Описывает один шаг обхода:
- `rel` — имя связи.
- `direction` — направление шага:
  - `"out"`: `(src) -[rel]-> (dst)`
  - `"in"`:  `(src) <-[rel]- (dst)`
- `type_filter` — ожидаемый тип целевого узла для шага (опционально).

## PathSpec

```python
@dataclass(frozen=True)
class PathSpec:
    seed_type: str
    steps: Sequence[Step]
```

- `seed_type` — тип стартовых узлов.
- `steps` — последовательность шагов.

## GraphStore

```python
class GraphStore(Protocol):
    def upsert_node(self, node: Node) -> None: ...
    def upsert_edge(self, edge: Edge) -> None: ...
    def bulk_upsert(self, nodes: Sequence[Node], edges: Sequence[Edge]) -> None: ...
    def iter_nodes(self, type_filter: Optional[str]=None) -> Iterable[Node]: ...
    def iter_edges(self, rel_filter: Optional[str]=None) -> Iterable[Edge]: ...
```

Назначение:
- хранение и обновление сущностей и связей;
- выдача полного набора узлов/ребер для построения внешних индексов или диагностики

Ожидаемое поведение:
- `upsert_node` / `upsert_edge` должны быть идемпотентны относительно ключей узла/ребра (повторный вызов не должен создавать копии)
- `bulk_upsert` — оптимизированный путь для пакетной записи

## GraphQuery

```python
class GraphQuery(Protocol):
    def neighbors(self, src_type: str, rel: str,
                  src_ids: Sequence[str], dst_type: Optional[str]=None,
                  direction: str="out") -> List[str]: ...

    def traverse(self, seed_ids: Sequence[str], path: PathSpec) -> List[str]: ...

    def subgraph(self, seed_ids: Sequence[str], seed_type: str, depth: int=1) -> dict: ...
```

### neighbors

Возвращает список `id` соседних узлов, достижимых по `rel` в направлении `direction`
- `src_type` — тип источника
- `src_ids` — идентификаторы стартовых узлов
- `dst_type` — опциональный фильтр по типу целевых узлов

### traverse

Обход по заранее описанному пути `PathSpec`
Обычно возвращает конечные `id` после применения всех шагов

### subgraph

Возвращает сериализуемое представление подграфа вокруг `seed_ids` на глубину `depth`
Формат результата определяется реализацией backend’а (рекомендуется возвращать `{"nodes": [...], "edges": [...]}`)
