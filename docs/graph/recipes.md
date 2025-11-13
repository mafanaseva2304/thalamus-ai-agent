# Рецепты

## Документы для актива (через модель или напрямую)
```python
from thalamus.graph.interfaces import Step, PathSpec
path_via_model = PathSpec(
  seed_type="Asset",
  steps=[Step("USES","out","Model"), Step("DESCRIBED_BY","out","Document")]
)

path_direct = PathSpec(
  seed_type="Asset",
  steps=[Step("DESCRIBED_BY","out","Document")]
)
# g.traverse(["A1"], path_via_model)
```

## Активы, связанные с документом (обратный обход)
```python
path_assets_from_doc = PathSpec(
  seed_type="Document",
  steps=[Step("DESCRIBED_BY","in","Model"), Step("USES","in","Asset")]
)
```

## Подграф вокруг актива
```python
sg = g.subgraph(["A1"], "Asset", depth=2)
# sg["nodes"] / sg["edges"] — можно визуализировать или собрать "контекстную карточку"
```

## Фильтры типов и вайлдкард
```python
# любой сосед по USES (без фильтра), "*" == None
g.neighbors("Asset", "USES", ["A1"], dst_type="*", direction="out")
```

## Переопределение канонизации ID
```python
from thalamus.graph.ids import set_canon_strategy
set_canon_strategy(lambda s: s.strip().lower().replace(" ", "_"))
```

## Быстрая проверка профиля в тестах
```python
import os
os.environ["THALAMUS_GRAPH_PROFILE"] = "docs/graph/refinery.yml"
os.environ["THALAMUS_GRAPH_ENFORCE"] = "1"
```

## Профиль для модуля (YAML)
Пояснения по настройке «под свои типы»
1. Добавить свои узлы/связи в YAML
Например нужен тип `Supplier` и ребро `PROVIDED_BY`:
```yaml
nodes: [Asset, Model, Document, Site, Supplier]
relations:
  - {name: PROVIDED_BY, dir: out, src: Model, dst: Supplier}
```
Активируйте профиль через ENV или `set_active_profile(...)`

2. Задать собственные имена рёбер в ingestion-маппинге
```python
from thalamus.graph.ops import IngestMapping
mapping = IngestMapping(
  rel_uses="UTILIZES",            # имя вместо USES
  rel_described_by="HAS_DOC",
  rel_located_at="AT_SITE",
  # а также поля meta, из которых брать идентификаторы
)
```

3. Если включtн ENFORCE (`THALAMUS_GRAPH_ENFORCE=1`), не забудьте,
что все используемые вами ребра и типы должны быть описаны в профиле — иначе будет ValueError
