
# Нормализация текста (`thalamus.docio.normalize`)

### `cleaners.py`
- `remove_headers_footers(pages: List[str]) -> List[str]`  
  Удаляет повторяющиеся колонтитулы (верх/низ) на основе частоты и подсказок из `settings.HEADER_FOOTER_HINTS` 
  Работает **только если** `CLEAN_HEADERS_FOOTERS=True` **и** `HEADER_FOOTER_HINTS` непустой
- `dehyphenate(text: str) -> str` — склейка переносов `"-\n"` и чистка хвостовых пробелов.
- `normalize_spaces(text: str) -> str` — схлопывание множественных пробелов и пустых строк

### `text_norm.py`
- `unify_lookalikes(text: str) -> str` — замены визуально похожих символов (напр., `оС` → `°C`, `СО2` → `CO2`)
- `normalize_units(text: str) -> str` — унификация единиц (например, `град. C` → `°C`)
- `normalize_text(text: str) -> str` — композиция из двух шагов выше

Обычно нормализация вызывается внутри пайплайна при сборке абзацев:  
см. `thalamus.processing.document._rebuild_blocks_from_pages`
