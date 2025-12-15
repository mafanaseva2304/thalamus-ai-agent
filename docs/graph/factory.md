# Фабрика GraphStore

Модуль: `thalamus.graph.factory`

`make_graph_store()` создает конкретную реализацию `GraphStore` по типу backend’а

## make_graph_store(kind, **kwargs)

Поддерживаемые значения `kind`:
- `memory` — in-memory реализация (удобно для тестов)
- `parquet` — файловое хранилище (обычно каталог `.graph`)
- `weaviate` — хранение узлов/ребер в Weaviate

Примеры:

```python
from thalamus.graph.factory import make_graph_store

store = make_graph_store("memory")
store = make_graph_store("parquet", base_dir=".graph")
store = make_graph_store("weaviate", url="http://localhost:8080", api_key=None)
```

Параметры:
- `parquet`: `base_dir` (str|None)
- `weaviate`:
  - `url` (обязателен)
  - `api_key` (optional)
  - `node_class` (default: `"ThGraphNode"`)
  - `edge_class` (default: `"ThGraphEdge"`)

## make_default_graph_store()

Создает store из переменных окружения:

- `THALAMUS_GRAPH_BACKEND` = `memory|parquet|weaviate` (default: `parquet`)

Для `parquet`:
- `THALAMUS_GRAPH_DIR` (default: `.graph`)

Для `weaviate`:
- `THALAMUS_GRAPH_WEAVIATE_URL` (default: `http://localhost:8080`)
- `THALAMUS_GRAPH_WEAVIATE_API_KEY` (optional)
- `THALAMUS_GRAPH_NODE_CLASS` (default: `ThGraphNode`)
- `THALAMUS_GRAPH_EDGE_CLASS` (default: `ThGraphEdge`)
