# API: `process_document()`

Файл: `thalamus/processing/document.py`

```python
from thalamus.processing.document import process_document
```

---

## Сигнатура

```python
def process_document(
    path: str,
    *,
    readers: Sequence[Reader] | None = None,
    reader_order: str = "docling_then_fitz",
    pre_ocr: bool = False,
    out_folder: str | None = None,
    base_meta: Dict | None = None,
    chunk_strategy: Optional[str] = None,
    chunk_params: Optional[Dict] = None,
) -> Path:
    ...
```

---

## Параметры

### `path: str`
Путь к обрабатываемому документу

### `readers: Sequence[Reader] | None`
Если передано — используется ровно этот список reader-ов (в указанном порядке)
Если `None` — список берется из `thalamus.docio.readers.get_readers(order=reader_order)`

### `reader_order: str`
Строковый ключ порядка reader-ов для `get_readers()`
Используется только если `readers is None`

### `pre_ocr: bool`
Если `True` и файл — PDF, processing сначала делает PDF “поисковым” (OCR), затем парсит уже OCR-версию

### `out_folder: str | None`
Дополнительная поддиректория внутри `settings.OUT_DIR`

- если `None`: `out/<slug>/…`
- если `"demo"`: `out/demo/<slug>/…`

### `base_meta: dict | None`
Произвольные метаданные, которые попадут в каждый чанк (`meta`) и в `config.json`

сюда кладут доменные поля:
- `lang`, `vendor`, `model_id`, `installation_id`, `doc_type`, …

### `chunk_strategy: str | None`
Стратегия чанкинга, прокидывается в `thalamus.docio.chunk.chunkize()`

### `chunk_params: dict | None`
Параметры стратегии чанкинга, прокидываются в `chunkize(..., params=chunk_params)`

---

## Возвращаемое значение

`Path` на созданную папку результата `out_dir`

---

## Ошибки

- `FileNotFoundError`, если `path` не существует
- `RuntimeError`, если не удалось распарсить документ ни одним reader-ом

---

## Примеры

### 1 Обработка markdown

```python
out_dir = process_document(
    "docs/spec.md",
    base_meta={"lang": "ru", "doc_scope": "internal"},
)
```

### 2 Явно задать reader-ы

```python
from thalamus.docio.readers.text_md import MarkdownReader, TextReader

out_dir = process_document(
    "docs/spec.md",
    readers=[MarkdownReader(), TextReader()],
)
```

### 3 Управлять чанкингом

```python
out_dir = process_document(
    "docs/manual.pdf",
    chunk_strategy="fixed",
    chunk_params={"chunk_size_chars": 1400, "overlap_chars": 150},
)
```
