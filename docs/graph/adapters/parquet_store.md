# ParquetGraph

`ParquetGraph` — адаптер графа, который хранит узлы и ребра на диске в виде `.parquet` файлов

Подходит для:
- локального хранения графа,
- сценариев, где нужен простой persist без внешней БД,
- небольших/средних графов

---

## Где хранится граф

При создании через `ParquetGraph.from_path(base_dir)` создается директория `base_dir`
(по умолчанию `.graph`), внутри которой лежат:

- `nodes.parquet`
- `edges.parquet`

и lock-файлы:

- `nodes.parquet.lock`
- `edges.parquet.lock`

---

## Формат файлов

### `nodes.parquet`

Колонки:

- `type` — тип узла (`Asset`, `Document`, ...)
- `id` — идентификатор узла
- `props_json` — JSON-строка свойств

### `edges.parquet`

Колонки:

- `src_type`, `src_id`
- `rel`
- `dst_type`, `dst_id`
- `props_json` — JSON-строка свойств ребра

---

## Переменные окружения

### `THALAMUS_GRAPH_ENFORCE`

Если `THALAMUS_GRAPH_ENFORCE=1`, при `upsert_edge(...)` выполняется проверка схемы через
`assert_allowed_edge(...)` по активному профилю

---

## Канонизация ID (важно)

При записи **узлов и ребер** выполняется `canonize_id(...)` **только** для типов:

- `Asset`
- `Site`

Для остальных типов ID сохраняются как есть

Это позволяет иметь устойчивую идентичность активов/площадок, не зависящую от регистра/разделителей

---

## GraphStore API

### `from_path(base_dir: str | None) -> ParquetGraph`

Создает директорию и возвращает инстанс:

```python
g = ParquetGraph.from_path(".graph")
```

### `upsert_node(node: Node)`

- Загружает `nodes.parquet` (или создает пустую таблицу)
- Ищет строку по ключу `(type, id)` (с учетом канонизации для `Asset/Site`)
- Если найдено — мерджит `props_json`
- Иначе — добавляет новую строку
- Сохраняет файл под `FileLock`

### `upsert_edge(edge: Edge)`

- При `ENFORCE=1` валидирует ребро
- Загружает `edges.parquet`
- Ищет строку по полному ключу ребра `(src_type, src_id, rel, dst_type, dst_id)` (с канонизацией `Asset/Site`)
- Мерджит `props_json` или добавляет новую строку
- Сохраняет под `FileLock`

### `bulk_upsert(nodes, edges)`

Сейчас реализован как последовательные `upsert_*` в цикле (просто, но не оптимально для больших объемов)

### `iter_nodes(type_filter=None)`

Читает `nodes.parquet`, парсит `props_json` обратно в dict и отдает `Node(...)`

### `iter_edges(rel_filter=None)`

Аналогично узлам, но для ребер

---

## GraphQuery API

### `neighbors(...)`

Работает “таблично”:

- грузит `edges.parquet` целиком,
- фильтрует DataFrame по типу/rel/списку ID,
- возвращает список соседей с уникализацией порядка

Важно: здесь **нет автоматической канонизации входных `src_ids`**.
Если вы запрашиваете соседей для `Asset/Site`, желательно подавать ID уже в канонизированном виде
(или придерживаться единого канона при построении графа)

### `traverse(seed_ids, path)`

Пошагово вызывает `neighbors(...)` по `PathSpec`, обновляя `curr_type` по `step.type_filter`

### `subgraph(seed_ids, seed_type, depth=1)`

Строит подграф вокруг seed-узлов:

- расширяет фронтир на `depth` шагов,
- добавляет связи в обе стороны,
- подтягивает props узлов из `nodes.parquet`,
- props ребер в текущей реализации **не возвращаются** (в ответе стоят `{}`)

---

## Пример использования

```python
from thalamus.graph.adapters import ParquetGraph
from thalamus.graph.schema import Node, Edge

g = ParquetGraph.from_path(".graph")

g.upsert_node(Node("Asset", "qr-116", {"kind": "PAK"}))  # будет канонизирован
g.upsert_node(Node("Site", "gfu-2", {"name": "ГФУ-2"}))  # будет канонизирован
g.upsert_edge(Edge("Asset", "QR-116", "LOCATED_AT", "Site", "GFU-2"))
```

---

## Практические заметки

- Каждый `upsert_*` читает и пишет parquet-файл. Для больших графов это станет узким местом.
- `FileLock` защищает от одновременной записи несколькими процессами, но чтение все равно происходит целиком
