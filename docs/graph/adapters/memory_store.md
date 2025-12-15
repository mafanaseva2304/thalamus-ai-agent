# MemoryGraphStore

`MemoryGraphStore` — минималистичная реализация `GraphStore` и `GraphQuery`, хранящая граф в памяти процесса

Подходит для:
- unit-тестов,
- быстрых прототипов,
- демо-режимов без хранения на диске

Не подходит для:
- долговременного хранения,
- совместного доступа между процессами,
- очень больших графов (ограничение памятью)

---

## Хранилище данных

Внутри используются два словаря:

- `_nodes: Dict[(type, id), props]`
- `_edges: Dict[(src_type, src_id, rel, dst_type, dst_id), props]`

Т.е. **ключ** вершины — пара `(тип, id)`, ключ ребра — полный идентификатор ребра

---

## Переменные окружения

### `THALAMUS_GRAPH_ENFORCE`

Если `THALAMUS_GRAPH_ENFORCE=1`, при `upsert_edge(...)` выполняется проверка схемы через
`assert_allowed_edge(rel=..., src_type=..., dst_type=..., direction="out")`

Если переменная не `"1"` — проверка не выполняется

---

## GraphStore API

### `upsert_node(node: Node) -> None`

- Если узел уже существует — его `props` **мерджатся** (старые + новые)
- Если поля в `node.props` совпадают с существующими — новые значения **перезаписывают** старые

Канонизация `id` **не выполняется**

### `upsert_edge(edge: Edge) -> None`

- Если ребро уже существует — `props` мерджатся аналогично узлам
- При включенном `ENFORCE` валидируется по активному профилю

Канонизация ID **не выполняется**

### `bulk_upsert(nodes, edges) -> None`

Последовательно вызывает `upsert_node` и `upsert_edge` для каждого элемента

### `iter_nodes(type_filter=None) -> Iterable[Node]`

Возвращает узлы, опционально фильтруя по `type`

### `iter_edges(rel_filter=None) -> Iterable[Edge]`

Возвращает ребра, опционально фильтруя по `rel`

---

## GraphQuery API

### `neighbors(src_type, rel, src_ids, dst_type=None, direction="out") -> List[str]`

Возвращает список ID соседних вершин для множества исходных `src_ids`

- `direction="out"`: ищет ребра `src_type/src_id -[rel]-> dst_type/dst_id`
- `direction="in"`: ищет “входящие”, т.е. `dst_type/dst_id <-[rel]- src_type/src_id`

Параметр `dst_type`:
- `None` или `"*"` — тип не фильтруется
- иначе — фильтрация по типу “противоположной” вершины

Результат **уникализируется с сохранением порядка**

### `traverse(seed_ids, path: PathSpec) -> List[str]`

Делает пошаговый обход по `PathSpec`:

- текущий тип стартует с `path.seed_type`
- на каждом шаге вызывается `neighbors(...)`
- если в `Step` задан `type_filter`, то **текущий тип обновляется** на этот `type_filter`

Важно: если `type_filter` не задан, текущий тип не меняется — это допускает “смешанные типы”,
но ответственность за корректность такого пути остается на вызывающей стороне

### `subgraph(seed_ids, seed_type, depth=1) -> dict`

Строит подграф вокруг множества стартовых узлов:

- расширяет “фронтир” на `depth` шагов
- добавляет ребра и узлы **в обе стороны** (по исходящим и входящим ребрам)
- возвращает словарь:

```json
{
  "nodes": [{"type": "...", "id": "...", "props": {...}}, ...],
  "edges": [{"src_type": "...", "src_id": "...", "rel": "...", "dst_type": "...", "dst_id": "...", "props": {...}}, ...]
}
```

---

## Пример использования

```python
from thalamus.graph.adapters import MemoryGraphStore
from thalamus.graph.schema import Node, Edge

g = MemoryGraphStore()

g.upsert_node(Node("Asset", "QR-116", {"kind": "PAK"}))
g.upsert_node(Node("Model", "modcon:mod-1022", {"vendor": "modcon"}))
g.upsert_edge(Edge("Asset", "QR-116", "USES", "Model", "modcon:mod-1022"))

# соседи
models = g.neighbors("Asset", "USES", ["QR-116"], dst_type="Model")
```

---

## Замечания по семантике (важно понимать при использовании)

- `MemoryGraphStore` не канонизирует ID — если в разных местах системы приходят разные формы ID,
  вы получите разные вершины. Если вам нужен канон, приводите ID заранее или используйте другой адаптер.
