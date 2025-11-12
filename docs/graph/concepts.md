## Сущности и связи

- **Node**: `type: str`, `id: str`, `props: dict`
  - базовые типы: `Asset`, `Model`, `Document`, `Site`
  - доменные роли — в `props.kind` (напр., `{"kind":"PAK"}`)
- **Edge**: `src(type,id)` `-[rel]->` `dst(type,id)` + `props`

## Профили (profiles/core.yml)
Профиль задает допустимые типы и связи: `USES`, `DESCRIBED_BY`, `PART_OF`, `LOCATED_AT`, `SUPERSEDES`, `TRANSLATES`, `REFERS_TO`.
Проект может расширять/заменять профиль своим YAML

## Путь/DSL
- **Step**: `(rel, direction, type_filter?)`
- **PathSpec**: `seed_type + [steps...]`
- `traverse(seed_ids, PathSpec)` возвращает список ID на конце пути

## Пример “документы актива через модель”:
```Asset -(USES)-> Model -(DESCRIBED_BY)-> Document``` 

## Канонизация ID
Для `Asset`/`Site` по умолчанию: верхний регистр и только `A-Z0-9`. Стратегию можно заменить (см. `thalamus.graph.ids`)

