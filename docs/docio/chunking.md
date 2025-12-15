# Chunking (`thalamus.docio.chunk`)

Чанкинг превращает список `TextBlock` в список `Chunk` с метаданными:
- страницы (`page_from/page_to`),
- секции (`section_path`),
- тип чанка (`chunk_type`),
- модальность (`modality="text"`),
- источники (`source_block_ids`).

Файлы:
- `thalamus/docio/chunk/chunkers.py` — `sectionize`, `build_chunker`, `chunkize`
- `thalamus/docio/chunk/strategies.py` — реализации стратегий

---

## 1 `sectionize(blocks)`

Назначает `section_path` всем `TextBlock` на основе заголовков (`is_heading=True`)

Правила уровня:
1) сначала пытается извлечь числовой префикс (`1`, `1.2`, `2.3.4`) — уровень = глубина номера,
2) если нет — берет `meta["heading_level"]` (из markdown `#`, `##`, …)

Заголовок чистится от `#` через regex

**Важно:** функция не мутирует блоки, а возвращает новые через `dataclasses.replace`

Побочный эффект дизайна:
- если **нет** `is_heading=True` или `heading_level`, `section_path` останется пустым
- если markdown-ридер кладет в `TextBlock.text` строку с `#`, нормально: `sectionize` ее чистит

---

## 2 `build_chunker(strategy, params)`

Роутер стратегий:
- `fixed` -> `FixedSizeChunker`
- `recursive` -> `RecursiveChunker` (default)
- `semantic` -> `SemanticChunker` (пока заглушка)

Параметры берутся из:
- `params`, если переданы,
- иначе из `settings.*`

---

## 3 `chunkize(blocks, base_meta, *, strategy=None, params=None)`

- собрать чанкера,
- вызвать `chunker.chunkize(blocks, base_meta)`

`base_meta` — ключевой объект: туда обычно кладут `doc_id`, доменные поля, источники и т.п.  
Дальше стратегии подмешивают туда страницы/секции/тип чанка.

---

# Стратегии (`strategies.py`)

## Общий контракт: `Chunker`

```python
class Chunker(Protocol):
    def chunkize(self, blocks: list[TextBlock], base_meta: dict) -> list[Chunk]: ...
```

`_make_chunk()` создает `Chunk` и генерирует `chunk_id = new_id()`.

---

## `FixedSizeChunker`

Параметры:
- `chunk_size_chars`
- `overlap_chars`

Алгоритм:
- заголовки (`is_heading=True`) всегда отдельными чанками (и разрывают буфер)
- обычный текст режется по `chunk_size_chars` с overlap по символам
- метаданные для каждого блока:
  - `page_from/page_to`, `section_path`, `chunk_type`, `modality="text"`
  - + поля из `TextBlock.meta` (если не конфликтуют)

Плюсы:
- простота и предсказуемый размер

Минусы:
- может резать смысл посередине,
- overlap по символам иногда дает рваные границы
- если много заголовков - получится дисбаланс по размерам чанков на ingest (!стоит следить) 

---

## `RecursiveChunker`

Параметры:
- `limit_chars`
- `overlap_chars`
- `splits` (например `["\n\n", "\n", " "]`)

Ключевые свойства:
1) заголовки всегда отдельным чанком,
2) смена `section_path` -> принудительный flush без overlap (`force=True`),
3) если блок слишком длинный — он дробится по `splits`,
4) мягкий flush (`force=False`) оставляет хвост текста как overlap.

### фича: `pending_heading_text`
После чанка заголовка, первый текстовый чанк секции **один раз** префиксуется текстом заголовка
Сделано для улучшения retrieval: первый чанк секции содержит “якорь” заголовка

### Метаданные
При flush формируется `meta`, где добавляется:
- `page_from/page_to`
- `section_path`
- `modality="text"`
- `source_block_ids` (список `block_id` блоков-источников)

**Подводный камень:** если `TextBlock.block_id` не задан, в `source_block_ids` попадет `None`.  
На практике стоит сделать `block_id` обязательным на стороне reader/processing.

---

## `SemanticChunker` (TODO)

Сейчас бросает `NotImplementedError`

---

## Рекомендации по выбору стратегии

- `fixed` — когда важен строгий размер или можно использовать для пилота
- `recursive` (default) — обычно лучший компромисс для техдоков: хорошо обрабатывает секции и заголовки
- `semantic` — имеет смысл только после реализации и стабильных эмбеддингов на уровне предложений

См. `settings.md` для управления стратегиями через `THALAMUS_CHUNK_STRATEGY` и параметрами.
