# Retriever

Файл: `thalamus/retriever/retriever.py`

`Retriever` — слой поверх `VectorStore` и `Embeddings`, который реализует:

- текстовый поиск по вектору (`search_text`)
- гибридный поиск BM25 + вектор (`search_text_hybrid`)
- визуальный поиск (text -> visual, image -> visual) (`search_visual`, `search_image`)
- мультимодальный поиск с fusion текстового и визуального каналов (`search_mm`)
- дополнительные техники качества:
  - oversampling
  - нормализация скоров и веса каналов
  - reranker (cross-encoder)
  - MMR (диверсификация)
  - length-aware penalty (штрафы для слишком коротких и заголовков)

## Зависимости и входы

`Retriever` зависит от:

- `store: VectorStore` — должен уметь `query()`, `hybrid_query()` и (в multi-vector режиме) `available_vector_kinds()`
- `embedder: Embeddings` — должен уметь считать `embed_query_text()` и (для visual/mm режимов) `embed_mm_text()` / `embed_image()`
- `reranker: Optional[Reranker]` — опционально

Схема выдачи стора: список `Hit` (см. `docs/retrieval/schema.md`)

## API

### 1 `search_text()`: query -> text vectors

```python
hits = retr.search_text("температура печи", top_k=8, where={"doc_id": "doc_..."})
```

- Считает `qv = embedder.embed_query_text([query])[0]`
- Делает `store.query(qv, k=K, where=..., vector_kind=...)`
- Применяет length-aware penalty (если включен)
- Опционально применяет MMR (если `enable_mmr=True`)

### 2 `search_text_hybrid()`: BM25 + vectors

```python
hits = retr.search_text_hybrid("клапан отбора проб", top_k=8, alpha=0.5)
```

- Считает query embedding
- Вызывает `store.hybrid_query(query_text=..., query_embedding=..., alpha=...)`
- Дальше — как в `search_text`

`alpha` обычно интерпретируется стором как баланс BM25/векторов (зависит от реализации конкретного стора)

### 3 `search_image()`: image -> visual vectors

```python
hits = retr.search_image("out/images/fig_12.png", top_k=8)
```

- Считает `embedder.embed_image([path])`
- Ищет по named-vector `image_vector_kind` (по умолчанию `"image"`)
- Возвращает визуально близкие записи

### 4 `search_visual()`: text -> visual space (fusion image + mm_text)

```python
hits = retr.search_visual("P&ID схема подогревателя", top_k=8)
```

Это режим "images": текстовый запрос в визуальном пространстве
Внутри выполняются до 2 запросов:

- `mm_text(query) -> store.query(..., vector_kind="image")` (если `use_images=True`)
- `mm_text(query) -> store.query(..., vector_kind="mm_text")` (если `use_mm_text=True`)

Результаты сливаются через fusion (веса `weight_image` и `weight_mm_text`), затем (опционально) применяются rerank/MMR

### 5 `search_mm()`: text-channel + visual-channel

```python
hits = retr.search_mm("как выбрать режим работы?", top_k=8, alpha=0.5)
```

Глобальный мультимодальный режим:
- **текстовый канал:** `search_text_hybrid` (raw, без MMR)
- **визуальный канал:** `search_visual` (raw, без MMR на под-слиянии)
- затем делается **глобальный fusion** с весами `weight_text_channel` и `weight_visual_channel`
- затем (опционально) reranker
- затем (опционально) MMR один раз на итоговой fused-выдаче

### 6 `search()`
`search()` — дефолтный вызов, проксирует в `search_mm()`

## Named vectors и выбор `vector_kind`

Если стор поддерживает named-vectors, `Retriever` пытается выбрать корректный kind:
- для текстового поиска:
  - explicit (переданный пользователем), если есть
  - `self.text_vector_kind`, если доступен
  - `"text"`, если доступен
  - иначе первый доступный kind

Если стор single-vector, `vector_kind` не используется (передается `None`)

## Where-фильтры

Все методы принимают `where: Optional[Dict[str, Any]]` и передают его в стор. Формат фильтра зависит от реализации `VectorStore` (Weaviate/Qdrant/Chroma могут различаться), поэтому `Retriever` трактует `where` как opaque-словарь

