# Профили графа

Модули:
- `thalamus.graph.profile`
- `thalamus.graph.profiles/*`

Профиль (`Profile`) описывает разрешенные типы узлов и допустимые связи между ними

## Структура YAML профиля

Файл профиля — YAML со структурой:

```yaml
nodes:
  - Asset
  - Model
  - Document
  - Site

relations:
  - name: USES
    dir: out
    src: Asset
    dst: Model
```

Поля:
- `nodes` — список допустимых типов узлов
- `relations` — список правил связей:
  - `name` — имя связи;
  - `dir` — направление (`out` или `in`);
  - `src` — тип источника или `*`;
  - `dst` — тип назначения или `*`.

## Profile API

### Загрузка

- `load_core_profile()` — загрузить профиль по умолчанию, упакованный в пакет (`profiles/core.yml`)
- `load_profile_from_path(path)` — загрузить профиль из файла

### Активный профиль

- `set_active_profile(profile)` — установить активный профиль (или сбросить в `None`)
- `get_active_profile()` — получить активный профиль:
  - если профиль еще не задан, пытается прочитать `THALAMUS_GRAPH_PROFILE`;
  - иначе использует `load_core_profile()`

### Проверка разрешенности связи

`Profile.allows(rel, direction, src_type, dst_type) -> bool`

Проверяет наличие правила, допускающего данное ребро

### Жесткая проверка

`assert_allowed_edge(rel=..., src_type=..., dst_type=..., direction=...)`

Выбрасывает `ValueError`, если ребро запрещено активным профилем.  

## Рекомендации

- Профиль — контракт между ingestion, графом и инструментами, которые строят фильтры/обходы
- Если в домене появляются новые типы узлов или связи — сначала расширяйте профиль, затем добавляйте маппинги/запросы
