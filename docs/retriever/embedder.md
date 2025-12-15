# Embeddings

Файл: `thalamus/retriever/embedder.py`

Модуль задает контракты и реализации эмбеддеров:

- **`Embeddings`** — текстовый (и опционально image) эмбеддер в парадигме *multi-vector per object*
- **`VisualEmbeddings`** — визуальное пространство: `image` и `mm_text` (текст в том же пространстве, что и image)
- Реализации:
  - `SentenceTransformerEmbeddings` (текст; SentenceTransformers)
  - `ClipVisualEmbeddings` (визуал; open_clip)
  - `SiglipVisualEmbeddings` (визуал; transformers SigLIP)
  - `MultiModalEmbeddings` (композиция текст + визуал под единым интерфейсом)

## Контракт `Embeddings`

```python
class Embeddings(ABC):
    def embed_text(self, texts: List[str]) -> List[List[float]]: ...
    def embed_title(self, titles: List[str]) -> List[List[float]]: ...
    def embed_caption(self, captions: List[str]) -> List[List[float]]: ...
    def embed_ocr(self, ocr_texts: List[str]) -> List[List[float]]: ...
    def embed_query_text(self, texts: List[str]) -> List[List[float]]: ...
    def embed_image(self, image_paths: List[str]) -> List[List[float]]: ...
    def embed_kind(self, kind: str, payloads: List[str]) -> List[List[float]]: ...
    def vector_size(self, kind: str) -> Optional[int]: ...
```

Правила:

- Все методы принимают **список payload-ов одного вида** и возвращают **список векторов той же длины**
- `embed_query_text()` может отличаться от `embed_text()` (например, в E5-семействе используются префиксы `query:` vs `passage:`)
- `embed_image()` — опционален. Если конкретный эмбеддер не поддерживает изображения, он выбрасывает `NotImplementedError`
- `embed_kind(kind, payloads)` — унифицированный роутер для динамических вызовов

### Семантика kind-ов

Обычно используются такие имена (они должны совпадать с тем, как стор хранит named vectors):

- `text` — основной текстовый контент чанка
- `title` — заголовки (часто полезны как отдельное представление)
- `caption` — подписи к изображениям/таблицам
- `ocr` — OCR-текст (если присутствует)
- `image` — изображение (эмбеддинг картинки)
- `mm_text` — текст в визуальном пространстве (чтобы искать по картинкам текстовым запросом)

> Важно: список kind-ов и их смысл должны быть согласованы между ingest (`vector_kinds`), эмбеддером (`embed_kind`) и стором (`available_vector_kinds` / `add_multivectors`)

## `SentenceTransformerEmbeddings`

Текстовый эмбеддер на `sentence-transformers`. Все текстовые виды считаются одной моделью, но с разными префиксами:

- passage: `passage: ...` (`embed_text`, `embed_caption`, `embed_ocr` по умолчанию)
- title: `title: ...` (`embed_title`)
- query: `query: ...` (`embed_query_text`)

```python
emb = SentenceTransformerEmbeddings(
    model="intfloat/multilingual-e5-base",
    normalize=True,
)
qv = emb.embed_query_text(["как настроить ПАК?"])[0]
pv = emb.embed_text(["...параграф..."])[0]
```

`vector_size(kind)` возвращает размерность текстового пространства (после первого encode или дефолт `768`)

## `VisualEmbeddings`

Контракт визуального пространства:

- `embed_image(image_paths)` -> векторы изображений
- `embed_mm_text(texts)` -> векторы текста в **том же** пространстве

Это нужно для режимов:

- `image -> image` (near-duplicate / похожие картинки)
- `text -> image` (текстовый запрос ищет в визуальном индексе)

## `ClipVisualEmbeddings`

Реализация на `open_clip`:

- `encode_image` для изображений
- `encode_text` для mm_text
- L2-нормирование

Параметры:

- `clip_model`: например `"ViT-B-32"`
- `clip_pretrained`: например `"laion2b_s34b_b79k"`
- `device`: `"cuda" | "mps" | "cpu"` (автовыбор, если не задан)

## `SiglipVisualEmbeddings`

Реализация на HuggingFace SigLIP (`AutoModel`, `AutoProcessor`):

- `get_image_features` и `get_text_features`
- L2-нормирование

Параметры:

- `siglip_model`: например `"google/siglip-so400m-patch14-384"`
- `device`: `"cuda" | "mps" | "cpu"` (автовыбор, если не задан)

## `MultiModalEmbeddings`

Композиция: текстовый `Embeddings` + визуальный `VisualEmbeddings`

Поддерживает:

- все текстовые методы (`embed_text`, `embed_query_text`, `embed_kind("text"|"title"|...)`)
- `embed_image` и `embed_mm_text`
- `embed_kind("image")` и `embed_kind("mm_text")`

Фабрики:

```python
mm = MultiModalEmbeddings.from_siglip(
    text_model="intfloat/multilingual-e5-base",
    siglip_model="google/siglip-so400m-patch14-384",
)

# текстовый поиск
qv = mm.embed_query_text(["..."])[0]

# текст -> визуальное пространство
vq = mm.embed_mm_text(["P&ID схема печи"])[0]

# image -> визуальное пространство
iv = mm.embed_image(["out/images/fig_1.png"])[0]
```

