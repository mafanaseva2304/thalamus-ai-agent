# Schema: Node и Edge

Модуль: `thalamus.graph.schema`

## Node

```python
@dataclass(frozen=True)
class Node:
    type: str
    id: str
    props: Dict[str, Any] = field(default_factory=dict)
```

- `type` — тип сущности (например: `Asset`, `Model`, `Document`, `Site`)
- `id` — идентификатор узла (строка), используется как ключ
- `props` — дополнительные свойства (произвольный словарь)

## Edge

```python
@dataclass(frozen=True)
class Edge:
    src_type: str
    src_id: str
    rel: str
    dst_type: str
    dst_id: str
    props: Dict[str, Any] = field(default_factory=dict)
```

- `src_type/src_id` — источник
- `rel` — имя связи (например: `USES`, `DESCRIBED_BY`)
- `dst_type/dst_id` — назначение
- `props` — дополнительные свойства ребра

## Инварианты и соглашения

- Уникальность узла определяется парой `(type, id)`
- Уникальность ребра обычно определяется пятеркой `(src_type, src_id, rel, dst_type, dst_id)`; конкретные store могут хранить дублей/версии — это контракт конкретного backend’а
- Типы узлов и имена связей должны согласовываться с активным `Profile` (см. `docs/graph/profile.md`)
