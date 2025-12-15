# Загрузка корпуса (`corpus_loader.py`)

`corpus_loader` читает результаты `thalamus.processing` (файлы `chunks.jsonl`)
и выдает записи `ChunkRecord` для дальнейшей индексации

---

## Формат входа: `chunks.jsonl`

Ожидается JSONL, где каждая строка — объект с полями:

- `text: str`
- `meta: dict`

(остальные поля могут присутствовать, но не обязательны для загрузчика)

---

## `ChunkRecord`

Загрузчик формирует `ChunkRecord` (из `thalamus.schemas.ingest`), используя:

- `id` — детерминированный `chunk_id_from(text, meta)`
- `text` — исходный текст чанка
- `meta` — метаданные из строки
- `vector_kinds` — список “видов” векторов для этого чанка (см. ниже)

---

## `vector_kinds` и маршрутизация по `modality`

Функция `_decide_kinds(meta)` выбирает список `vector_kinds` по `meta["modality"]`

Дефолтная таблица маршрутизации:

- `text` -> `["text", "title_if_heading"]`
- `table` -> `["text"]`
- `formula` -> `["text"]`
- `formula_context` -> `["text"]`
- `image_caption` -> `["caption", "image", "ocr_if_any"]`
- `image_context` -> `["text"]`

Если `modality` не распознана — используется `["text"]`

---

## API

### `iter_doc_chunks(doc_out_dir: Path) -> Iterable[ChunkRecord]`

Читает `doc_out_dir / "chunks.jsonl"` и итерирует чанки этого документа

```python
from pathlib import Path
from thalamus.ingest.corpus_loader import iter_doc_chunks

for rec in iter_doc_chunks(Path("out/manual_1")):
    print(rec.id, rec.vector_kinds)
```

---

### `iter_all_chunks(out_root: Path) -> Iterable[ChunkRecord]`

Итерирует все `*/chunks.jsonl` внутри `out_root`

```python
from pathlib import Path
from thalamus.ingest.corpus_loader import iter_all_chunks

for rec in iter_all_chunks(Path("out")):
    ...
```

---

## Поведение при ошибках строки

Если строка не парсится или не содержит нужных полей, она пропускается
