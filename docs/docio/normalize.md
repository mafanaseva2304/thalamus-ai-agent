# Нормализация (`thalamus.docio.normalize`)

Нормализация — это происходит перед чанкингом/эмбеддингами, нужна для:
- убрать колонтитулы (эвристически),
- склеить переносы,
- привести пробелы и пустые строки,
- поправить типовые “look-alike” символы/единицы измерения

---

## `cleaners.py`

Файл: `thalamus/docio/normalize/cleaners.py`

### `remove_headers_footers(pages: list[str]) -> list[str]`

Идея:
- берем **первую** и **последнюю** непустую строку каждой страницы,
- считаем частоты,
- строки, которые встречаются часто (`n > 2`) и совпадают с подсказками `settings.HEADER_FOOTER_HINTS`, считаем шумом,
- удаляем их как верхний/нижний колонтитул.

важно:
- работает только если вы переданы постраничные тексты (`pages`),
- **качество зависит от `HEADER_FOOTER_HINTS`** — без подсказок почти не сработает

Риск:
- при плохих подсказках можно вырезать “настоящие” строки

### `dehyphenate(text: str) -> str`

Склеивает переносы вида `сло-\nво` -> `слово`, затем чистит хвостовые пробелы перед `\n`.
Это полезно для PDF/сканов, где переносы часто ломают эмбеддинги и BM25 при ingest.

### `normalize_spaces(text: str) -> str`

- сжимает повторяющиеся пробелы/табы,
- нормализует “лишние пустые строки” (3+ -> 2)

---

## `text_norm.py`

Файл: `thalamus/docio/normalize/text_norm.py`

### `unify_lookalikes(text)`

Простая таблица замен:

```python
LOOKALIKE = {
    "оС": "°C",
    "СО2": "CO2",
    "СО": "CO",
    "Н2": "H2",
    "С2Н6": "C2H6",
}
```

### `normalize_units(text)`

Примеры нормализаций:
- `" %"` -> `"%"`,
- `"град. С"` -> `"°C"` (regex, insensitive).

### `normalize_text(text)`

Композиция:
`unify_lookalikes -> normalize_units`.

---

## Рекомендуемый порядок применения

Для текстов из PDF обычно хорошо работает:

```python
from thalamus.docio.normalize.cleaners import dehyphenate, normalize_spaces
from thalamus.docio.normalize.text_norm import normalize_text

clean = normalize_spaces(dehyphenate(normalize_text(raw_text)))
```

А для постраничного текста:

```python
from thalamus.docio.normalize.cleaners import remove_headers_footers

pages = remove_headers_footers(pages)
```

---

## Где управляется поведением

- включение/выключение колонтитулов — через `settings.CLEAN_HEADERS_FOOTERS`
- подсказки для колонтитулов — `settings.HEADER_FOOTER_HINTS`

См. `settings.md`.
