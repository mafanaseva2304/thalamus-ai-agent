# `thalamus.schemas.doc` — схема документа и чанков

Этот файл задает схемы для `docio`, `processing`, `ingest`, `retrieval`:
- ридеры возвращают `ParseResult` (блоки),
- чанкинг выдает `Chunk`,
- downstream может хранить/фильтровать/трассировать по `meta`, `section_path`, `source_block_ids`, `doc_id`

---

## Координаты: `BBox`

`BBox = (x0, y0, x1, y1)`  
Опционален. Для PDF-ридеров может быть в PDF-единицах, для OCR/скриншотов — в пикселях источника.  
Если reader координаты не знает — `bbox=None`.

---

## `ChunkType`

`ChunkType` описывает **семантику чанка**:

- `TEXT` — обычный текст
- `HEADING` — заголовок
- `TABLE` — табличный контент
- `FIGURE` — фигура/рисунок или его подпись (для мультимодальности)
- `FORMULA` — формулы
- `PARAM` — параметры/спецификации

Практический смысл:
- downstream может выбирать модальность/рендеринг/векторизацию по `chunk_type` и `modality`

---

## `EmbeddingMeta`

`EmbeddingMeta` хранит *метаинформацию* о рассчитанном векторе, но **не хранит сам вектор**:
- `model` — имя/путь модели
- `dim` — размерность
- `ts` — когда считали

Это удобно для:
- диагностики “каким emb это индексировалось”,
- инвалидирования при смене модели

---

## `BaseBlock`

Базовый класс для блоков (`TextBlock`, `TableBlock`, `ImageBlock`, `FormulaBlock`)

Ключевые поля:

- `block_id: str | None`  
  **Стабильный ID блока**. Его лучше генерировать детерминированно (например `f"{doc_id}:p{page}:t{idx}"`)
- `doc_id: str | None`  
  Ссылка на `Document.doc_id`
- `page: int`  
  1-based. Для непостраничных источников обычно `1`
- `section_path: list[str]`  
  Навешивается после чтения (например `sectionize()`), используется для фильтрации и контекста
- `meta: dict`  
  Произвольные дополнительные поля (`heading_level`, `para_idx`, …)
- `links: dict[str, list[str]]`  
  Универсальные связи между блоками:
  - `captionOf` — подпись к фигуре/таблице
  - `refersTo` — ссылка “см. рис. N”
  - `partOf` — вложенность/принадлежность
- `text_emb / image_emb / formula_emb: EmbeddingMeta | None`  

---

## Конкретные блоки

### `TextBlock`
- `text: str`
- `is_heading: bool` — признак заголовка (важно для `sectionize()` и для чанкинга)

### `TableBlock`
- `caption: str | None`
- `data: list[list[str]]` — нормализованный 2D массив строк

### `ImageBlock`
- `uri: str | None` — путь/URL до сохраненного изображения
- `caption: str | None`
- `ocr_text: str | None`
- `width/height: int | None`
- `md5: str | None` — для дедупа/кеша

### `FormulaBlock`
- `latex/mathml/as_text: str | None`
- `img_uri: str | None` — если формула рендерится в картинку
- `md5: str | None`

---

## `Document`

Верхнеуровневый контейнер документа (удобно для переиндексации/связывания):
- `doc_id: str`
- `source_uri, mime, page_count, md5`
- `meta: dict` — доменные поля (vendor/model/installation/doc_type…)

---

## `Chunk`

`Chunk` — то, что чаще всего хранится в vector store / индексе

- `chunk_id: str` — генерируется при чанкинге (`new_id()`), через UUID
- `text: str` — текст чанка
- `meta: dict` — ключевые фильтры/следы
  - `page_from/page_to`, `section_path`, `chunk_type`, `modality`, `source_block_ids`, …
- `chunk_type: ChunkType` — тип чанка
- `source_block_ids: list[str]` — откуда собран
- `doc_id, page_from, page_to, section_path, modality`

---

## `ParseResult`

Результат reader-а:
- `doc_id: str | None`
- `text_blocks/tables/images/formulas` — списки блоков

`ParseResult.empty()` — если все списки пустые
