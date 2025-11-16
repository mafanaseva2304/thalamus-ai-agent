# Нормализация текста

Модуль `thalamus.docio.normalize` включает:

- `cleaners.py`
  - `remove_headers_footers(pages: List[str]) -> List[str]` — удаляет повторяющиеся колонтитулы, опираясь на `settings.HEADER_FOOTER_HINTS`
  - `dehyphenate(text: str) -> str` — склейка переносов `"-\n"`, выравнивание хвостовых пробелов
  - `normalize_spaces(text: str) -> str` — схлопывание пробелов/пустых строк

- `text_norm.py`
  - `unify_lookalikes(text: str) -> str` — маппинг визуально похожих символов (°C/CO₂ и пр.)
  - `normalize_units(text: str) -> str` — унификация единиц измерений
  - `normalize_text(text: str) -> str` — композиция нормализаций (см. код)

Обычно нормализация вызывается в пайплайне сборки абзацев (см. `processing.document._rebuild_blocks_from_pages`)

## Пример

```python
from thalamus.docio.normalize.cleaners import remove_headers_footers, dehyphenate, normalize_spaces
from thalamus.docio.normalize.text_norm import normalize_text

txt = "Со-\nпли  \n\n  и   текст"
txt = normalize_spaces(dehyphenate(txt))
txt = normalize_text(txt)
```
