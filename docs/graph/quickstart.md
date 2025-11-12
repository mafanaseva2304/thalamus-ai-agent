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

g = ParquetGraph.from_path(".graph")   # nodes.parquet / edges.parquet
```


