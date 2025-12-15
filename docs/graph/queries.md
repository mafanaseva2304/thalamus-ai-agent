# Типовые запросы и построители путей

Модуль: `thalamus.graph.queries`

Цель модуля — дать стандартные маршруты обходов, которые согласованы с профилем

## make_documents_path_for_assets()

```python
def make_documents_path_for_assets(prof: Optional[Profile]=None) -> List[PathSpec]:
    ...
```

Возвращает список альтернативных `PathSpec`, ведущих от `Asset` к `Document`,
в зависимости от того, какие связи разрешены профилем

Типовые варианты:
1) Через модель:
`Asset -(USES)-> Model -(DESCRIBED_BY)-> Document`

2) Прямое описание:
`Asset -(DESCRIBED_BY)-> Document`

## documents_for_assets()

```python
def documents_for_assets(q: GraphQuery, asset_ids: Iterable[str], prof: Optional[Profile]=None) -> List[str]:
    ...
```

- Выполняет обход по всем путям из `make_documents_path_for_assets()`
- Объединяет результаты, удаляет дубликаты, сохраняет порядок появления

### Пример

```python
from thalamus.graph.queries import documents_for_assets

doc_ids = documents_for_assets(q, ["QR116", "PAK64AT5001A"])
```

Где `q` — реализация `GraphQuery` для выбранного backend’а
