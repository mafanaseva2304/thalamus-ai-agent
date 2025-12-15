# WeaviateGraphStore

`WeaviateGraphStore` — адаптер графа поверх **Weaviate v4**, использующий обычные коллекции
(без векторизации) для хранения узлов и ребер

Подходит для:
- общего графа в инфраструктуре,
- совместного доступа нескольких сервисов/процессов,
- случаев, когда уже используется Weaviate как основная БД/векторное хранилище

---

## Схема данных в Weaviate

Адаптер хранит данные в двух коллекциях:

### Коллекция узлов: `node_class` (по умолчанию `"ThGraphNode"`)

Свойства (properties):

- `type: TEXT` — тип узла
- `node_id: TEXT` — идентификатор узла
- `props_json: TEXT` — JSON-строка свойств узла

### Коллекция ребер: `edge_class` (по умолчанию `"ThGraphEdge"`)

Свойства:

- `src_type: TEXT`, `src_id: TEXT`
- `rel: TEXT`
- `dst_type: TEXT`, `dst_id: TEXT`
- `props_json: TEXT`

Векторизация отключена:

- `vectorizer_config = Configure.Vectorizer.none()`

---

## Переменные окружения

### `THALAMUS_GRAPH_ENFORCE`

Если `THALAMUS_GRAPH_ENFORCE=1`, при `upsert_edge(...)` выполняется `assert_allowed_edge(...)`
по активному профилю.

### `THALAMUS_GRAPH_MAX_FETCH`

Лимит на количество объектов, возвращаемых в `iter_nodes/iter_edges` одним запросом
По умолчанию: `10000`

---

## Подключение

Используется фабричный метод `connect(...)`

```python
from thalamus.graph.adapters import WeaviateGraphStore

g = WeaviateGraphStore.connect(
    url="http://localhost:8080",
    api_key=None,
    node_class="ThGraphNode",
    edge_class="ThGraphEdge",
)
```

Параметр `url` поддерживает варианты:

- `"local"` -> `weaviate.connect_to_local()`
- `"http://host:8080"` / `"https://host"` -> `weaviate.connect_to_custom(...)`

При `connect(...)` адаптер вызывает `_ensure_schema()` и создает коллекции, если их еще нет

---

## Канонизация ID (важно)

Как и `ParquetGraph`, адаптер канонизирует ID **только** для типов:

- `Asset`
- `Site`

Это происходит при записи узлов/ребер (`upsert_node`, `upsert_edge`)

---

## GraphStore API

### `upsert_node(node: Node)`

Алгоритм:

1. Канонизирует `node.id` для `Asset/Site`
2. Ищет существующий объект по фильтру:
   - `type == ntype AND node_id == nid`
3. Если найден — читает `props_json`, мерджит новые свойства и делает `update`
4. Если не найден — делает `insert`

### `upsert_edge(edge: Edge)`

1. При `ENFORCE=1` валидирует ребро
2. Канонизирует `src_id/dst_id` для `Asset/Site`
3. Ищет существующее ребро по фильтру всех полей ключа
4. `update` с merge `props_json` или `insert`

### `bulk_upsert(nodes, edges)`

Сейчас реализован как последовательные `upsert_*` (без batch API)

### `iter_nodes(type_filter=None)`

- Делает один `fetch_objects(..., limit=_MAX_FETCH)`
- Парсит `props_json`
- Возвращает `Node(type, node_id, props)`

### `iter_edges(rel_filter=None)`

Аналогично, но для ребер

---

## GraphQuery API

### `neighbors(...)`

Текущая реализация:

- сначала загружает **все** ребра (через `iter_edges(rel_filter=rel)`),
- затем фильтрует их в Python по `src_type/src_ids/dst_type` (и наоборот для direction="in")

### `traverse(seed_ids, path)`

Пошаговый обход через `neighbors(...)`, с обновлением `curr_type` по `step.type_filter`

### `subgraph(seed_ids, seed_type, depth=1)`

- Загружает все ребра
- Загружает все узлы (для индекса props)
- Расширяет фронтир в обе стороны на `depth` шагов
- Возвращает dict с `nodes` и `edges` (props ребер сейчас `{}`)

---

## Пример использования

```python
from thalamus.graph.adapters import WeaviateGraphStore
from thalamus.graph.schema import Node, Edge

g = WeaviateGraphStore.connect(url="http://localhost:8080")

g.upsert_node(Node("Asset", "qr-116", {"kind": "PAK"}))   # будет канонизирован
g.upsert_node(Node("Document", "doc_123", {"title": "Manual"}))

g.upsert_edge(Edge("Asset", "QR-116", "DESCRIBED_BY", "Document", "doc_123"))
docs = g.neighbors("Asset", "DESCRIBED_BY", ["QR116"], dst_type="Document")
```

---

