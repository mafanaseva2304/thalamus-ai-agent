# thalamus.graph.adapters.__init__

Файл `thalamus/graph/adapters/__init__.py` задает публичный API пакета `thalamus.graph.adapters`

```python
from .memory_store import MemoryGraphStore
from .parquet_store import ParquetGraph
from .weaviate_store import WeaviateGraphStore

__all__ = [
    "MemoryGraphStore",
    "ParquetGraph",
    "WeaviateGraphStore",
]
```

## Что это дает

- Упрощает импорт: можно писать `from thalamus.graph.adapters import ParquetGraph`
  вместо `from thalamus.graph.adapters.parquet_store import ParquetGraph`
- Зафиксирован официальный набор адаптеров (через `__all__`), которые считаются частью публичного интерфейса

## Рекомендуемые импорты

```python
from thalamus.graph.adapters import MemoryGraphStore, ParquetGraph, WeaviateGraphStore
```
