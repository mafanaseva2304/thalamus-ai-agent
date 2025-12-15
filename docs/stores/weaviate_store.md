# `thalamus/stores/weaviate_store.py`

## Назначение

`WeaviateStore` — реализация `VectorStore` поверх **Weaviate v4 (Collections API)**

Поддерживает:
- **single-vector** режим (один вектор на объект),
- **named vectors** (несколько векторов по именам) — для мультимодального поиска

Предполагается **одна коллекция** (по умолчанию `ThalamusChunk`) с набором текстовых свойств и self-provided векторами

---

## Подключение и параметры

### Конструктор

```python
WeaviateStore(
    url: str,
    api_key: str | None = None,
    class_name: str = "ThalamusChunk",
    vector_index_config: dict[str, Any] | None = None,
)
```

Параметры:
- `url`:
  - `"local"` — `weaviate.connect_to_local()`
  - `"http://host:8080"` / `"https://host"` — подключение через `connect_to_custom()`
- `api_key` — API ключ (если нужен)
- `class_name` — имя коллекции
- `vector_index_config`:
  - `None` -> **single-vector** коллекция
  - `dict[name -> VectorIndex config]` -> **named vectors**
    - пример ключей: `"text"`, `"image"`, `"title"` и т.д.
    - если значение `None`, будет использован HNSW + COSINE по умолчанию

Технические детали подключения:
- HTTP порт берется из URL (по умолчанию 8080/443)
- gRPC используется на порту **50051** (secure наследуется от схемы URL)

---

## Схема коллекции

При первом создании (если коллекции нет) `WeaviateStore` создает коллекцию с полями:

- `thid: TEXT` — детерминированный идентификатор чанка
- `text: TEXT` — текстовое содержимое
- `meta_json: TEXT` — метаданные, сериализованные в JSON
- `doc_id: TEXT`
- `chunk_type: TEXT`
- `modality: TEXT`
- `section_path_str: TEXT`

Векторизация отключена (используются self-provided vectors)

Важно: если коллекция уже существует, текущая версия **не проверяет совместимость** размеров/конфигурации векторов — ответственность на вызывающем коде

---

## Свойства и служебные методы

### `available_vector_kinds() -> List[str]`

Возвращает список доступных named vectors, если они настроены
В single-vector режиме возвращает `[]`

### `_is_named_vectors() -> bool`

Внутренняя проверка: коллекция сконфигурирована под named vectors или нет

### `raw_client`, `collection`, `close()`

- `raw_client` — исходный `weaviate.WeaviateClient`
- `collection` — объект коллекции `client.collections.get(class_name)`
- `close()` — закрывает клиент (если возможно)

---

## Фильтры (`where`) и `_to_filter()`

Методы `query()` и `hybrid_query()` принимают `where`, которое может быть:
- `None`
- уже готовый `weaviate.classes.query.Filter`
- словарь “похожий на weaviate-where”

Поддерживаются операции:
- `Equal`
- `NotEqual`
- `ContainsAny` / `In` (через массив)

Минимальный пример словаря:

```python
where = {"property": "doc_id", "operator": "Equal", "valueText": "doc_123"}
```

Для `ContainsAny`:

```python
where = {"property": "doc_id", "operator": "ContainsAny", "valueTextArray": ["doc_1", "doc_2"]}
```

---

## Реализация `VectorStore` API

### `add(...)` — single-vector

- Работает **только** если коллекция single-vector
- Если коллекция настроена под named vectors -> бросает `RuntimeError` и предлагает `add_multivectors()`

Запись идет через batch (`self.coll.batch.dynamic()`), в `properties` кладутся поля схемы, в `vector` — эмбеддинг

---

### `add_multivectors(...)` — named vectors

- Работает **только** если коллекция с named vectors
- Проверяет, что длины всех матриц в `vectors_by_kind` равны `len(ids)`
- На каждый объект формируется `vector` как словарь `{kind: vec}`, пропуски `None` игнорируются

---

### `delete(ids)`

Удаление по `thid` (как по свойству)
Список режется на чанки по 200 элементов, чтобы не упереться в ограничения операндов фильтра

---

### `count()`

Через агрегирование `coll.aggregate.over_all(total_count=True)`

---

### `query(query_embedding, k, where=None, vector_kind=None, return_vectors=False)`

Поиск `near_vector`

Особенности:
- В named vectors режиме выбирается `target_vector`:
  - если `vector_kind` задан -> используется он
  - иначе предпочтение `"text"`, если есть; иначе первый по алфавиту
- `score` приводится к шкале `score = max(0, 1 - distance)`
- в `Hit.meta` добавляется `weaviate_uuid` (если доступен)
- если `return_vectors=True`, то `Hit.vector` заполняется возвращенным вектором:
  - в single-vector это список
  - в named vectors это dict -> выбирается вектор `target_vector`

---

### `hybrid_query(query_text, query_embedding, k, vector_kind=None, alpha=0.5, where=None, return_vectors=False)`

Гибридный поиск `coll.query.hybrid(...)`

Особенности:
- `vector` может быть `None` -> получится чистый BM25/keyword поиск на стороне Weaviate
- `score` берется из `metadata.score`
- обработка `weaviate_uuid` и `return_vectors` аналогична `query()`

---

## Примеры использования

### Single-vector

```python
store = WeaviateStore(url="http://localhost:8080", class_name="ThalamusChunk")

store.add(
    ids=["c1","c2"],
    documents=["text 1","text 2"],
    metadatas=[{"doc_id":"d1"},{"doc_id":"d1"}],
    embeddings=[[0.1, 0.2], [0.0, 0.3]],
)

hits = store.query(query_embedding=[0.1, 0.2], k=5, where={"property":"doc_id","operator":"Equal","valueText":"d1"})
```

### Named vectors (мультимодальность)

```python
vec_cfg = {
  "text":  None,
  "image": None,
}

store = WeaviateStore(
    url="http://localhost:8080",
    class_name="ThalamusChunkMM",
    vector_index_config=vec_cfg,
)

store.add_multivectors(
    ids=["c1"],
    documents=["caption..."],
    metadatas=[{"modality":"image_caption"}],
    vectors_by_kind={"text":[[0.1,0.2]], "image":[[0.01,0.02]]},
)

hits = store.query(query_embedding=[0.01,0.02], k=5, vector_kind="image")
```
