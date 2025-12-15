# thalamus.graph

`thalamus.graph` — слой предметного графа, который позволяет:
- хранить сущности (узлы) и связи (ребра) между ними;
- ограничивать допустимые типы узлов/связей профилем (`Profile`);
- выполнять типовые обходы графа через интерфейс `GraphQuery`;
- строить граф из ingestion-метаданных (`upsert_from_ingest_meta`)

## Основные понятия

- **Node** — узел графа: `(type, id, props)`
- **Edge** — ребро: `(src_type, src_id) -[rel]-> (dst_type, dst_id)`, плюс `props`
- **Profile** — декларативное описание допустимых типов узлов и связей (YAML)
- **GraphStore** — хранилище графа (upsert/итераторы)
- **GraphQuery** — интерфейс запросов к графу (neighbors/traverse/subgraph)
- **PathSpec** — спецификация пути обхода (seed_type + список шагов `Step`)

## Быстрый старт

### 1 Активировать профиль (опционально)

По умолчанию загружается `profiles/core.yml`  
Чтобы использовать кастомный профиль — задайте переменную окружения:

- `THALAMUS_GRAPH_PROFILE=/path/to/profile.yml`

Или установите профиль программно:

```python
from thalamus.graph.profile import set_active_profile, load_profile_from_path

set_active_profile(load_profile_from_path("/path/to/profile.yml"))
```

### 2 Создать GraphStore

```python
from thalamus.graph.factory import make_graph_store

store = make_graph_store("memory")
# или
store = make_graph_store("parquet", base_dir=".graph")
# или
store = make_graph_store("weaviate", url="http://localhost:8080")
```

Либо через `make_default_graph_store()` и ENV, см. `docs/graph/factory.md`

### 3 Заполнить граф из ingestion-меты

```python
from thalamus.graph.ops import upsert_from_ingest_meta

meta = {
  "asset_id": "QR-116",
  "asset_kind": "PAK",
  "site_id": "GFU2",
  "site_name": "ГФУ-2",
  "model_id": "modcon:mod-1022",
  "vendor": "modcon",
  "model_name": "MOD-1022",
  "doc_id": "doc_8826b317f1040f6b",
  "doc_title": "86391-22",
  "lang": "ru",
}

upsert_from_ingest_meta(meta, store)
```

### 4 Делать обходы

`GraphStore` отвечает за хранение, а `GraphQuery` — за запросы
Конкретная реализация `GraphQuery` определяется backend’ом

Для типовой задачи “получить документы по списку активов” можно использовать `documents_for_assets()`

---

## документация

- `docs/graph/index.md` — общий обзор и навигация
- `docs/graph/schema.md` — типы `Node`/`Edge`
- `docs/graph/interfaces.md` — `GraphStore`/`GraphQuery`/`PathSpec`
- `docs/graph/profile.md` — профили и правила разрешенных связей
- `docs/graph/profile_core.md` — профиль по умолчанию (`profiles/core.yml`)
- `docs/graph/ids.md` — канонизация идентификаторов
- `docs/graph/ops.md` — построение графа из ingestion-меты
- `docs/graph/queries.md` — готовые построители путей и helper-обходы
- `docs/graph/factory.md` — создание store по backend’у/ENV