# `thalamus/stores/vector_base.py`

## Назначение

Модуль определяет абстрактный интерфейс **векторного стора** `VectorStore` для задач retrieval

Интерфейс учитывает два варианта хранения эмбеддингов:

1. **Single-vector** — у объекта один вектор (как правило, “text”)
2. **Multi-vector / Named vectors** — у объекта несколько векторов по “видам” (например `text`, `title`, `image`, `ocr`), если движок это поддерживает

Выход поиска унифицирован в виде списка `Hit` (`thalamus.schemas.retrieval.Hit`)

---

## Класс `VectorStore`

### `add(ids, documents, metadatas, embeddings) -> None`

Добавляет объекты в single-vector хранилище

Параметры:
- `ids`: список идентификаторов (обычно `thid` / id чанка)
- `documents`: список текстов (обычно содержимое чанка)
- `metadatas`: список метаданных (dict) для каждого документа
- `embeddings`: список векторов (один вектор на документ)

Ожидается, что длины всех списков одинаковы

---

### `add_multivectors(ids, documents, metadatas, vectors_by_kind) -> None`

Добавляет объекты в мультимодальное хранилище с **несколькими векторами**

`vectors_by_kind` имеет вид:

```python
{
  "text":  [[...], [...], ...],
  "title": [[...], [...], ...],
  "image": [[...], [...], ...],
}
```

Требования:
- размер каждого списка в `vectors_by_kind[kind]` должен совпадать с `len(ids)`
- для пропусков допускаются `None`/пустые значения в отдельных позициях — реализация должна корректно игнорировать такие элементы

---

### `delete(ids: Iterable[str]) -> None`

Удаляет объекты по их идентификаторам

---

### `count() -> int`

Возвращает количество объектов в коллекции/хранилище

---

### `query(query_embedding, k, where=None, vector_kind=None, return_vectors=False) -> List[Hit]`

Векторный поиск (nearest neighbors)

Параметры:
- `query_embedding`: вектор запроса
- `k`: top-k
- `where`: фильтр по метаданным/полям (формат зависит от реализации)
- `vector_kind`: имя “вида” вектора (актуально для named vectors)
- `return_vectors`: если `True`, реализация **должна** (если возможно) заполнить `Hit.vector`

Возвращает: `List[Hit]` со значениями:
- `Hit.id` — id объекта (например `thid`)
- `Hit.text` — текст (если хранится)
- `Hit.meta` — метаданные
- `Hit.score` — скор релевантности (нормирование на усмотрение реализации)
- `Hit.vector` — опционально, вектор результата (если `return_vectors=True`)

---

### `hybrid_query(query_text, query_embedding, k, vector_kind=None, alpha=0.5, where=None, return_vectors=False) -> List[Hit]`

Гибридный поиск: сочетает lexical-компонент (BM25/keyword) и vector-компонент

Параметры:
- `query_text`: текст запроса (для BM25)
- `query_embedding`: вектор запроса (может быть `None`, тогда остается чистый keyword/BM25)
- `alpha`: смешивание (обычно `0..1`, где ближе к 1 — больше веса векторной части; конкретная семантика зависит от движка)
- остальные параметры аналогичны `query()`

Если `return_vectors=True`, реализация должна заполнить `Hit.vector` эмбеддингом векторной части (как правило, `text`-вектор)
