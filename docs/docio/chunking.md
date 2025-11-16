# Секционирование и чанкинг

`thalamus.docio.chunk.chunkers` реализует два шага:

## 1 `sectionize(blocks: List[TextBlock]) -> List[TextBlock]`
Создает `section_path` у `TextBlock` на основе числовых заголовков вида `1`, `1.1`, `2.3.4`. возвращает новые блоки с проставленным путем

## 2 `chunkize(blocks: List[TextBlock], base_meta: Dict) -> List[Chunk]`
Собирает окна по предложениям в интервале `[MIN..MAX]` слов (границы — из `settings`), с перекрытием в `CHUNK_OVERLAP_SENTENCES`. Заголовки идут отдельными чанками (`ChunkType.HEADING`)

В метаданные чанка пишутся:
- `page_from`/`page_to` (сейчас `page_to=None`, при необходимости можно расширить);
- `section_path` — список заголовков/номеров разделов;
- `chunk_type` — `"HEADING"` или `"TEXT"`;
- плюс все поля из `base_meta`

## Пример

```python
from thalamus.docio.chunk.chunkers import sectionize, chunkize

blocks_struct = sectionize(text_blocks)
chunks = chunkize(blocks_struct, base_meta={"doc_title":"Manual", "lang":"ru"})
```

Генерация `chunk_id` делается через `thalamus.utils.ids.new_id()` — стабильные UUID/хеши на ваше усмотрение
