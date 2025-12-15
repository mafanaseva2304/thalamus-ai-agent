# Санитизация метаданных (`meta_sanitize.py`)

## Зачем

Разные сторы и индексы обычно ожидают метаданные в виде:

- примитивов (`str/int/float/bool`)
- иногда — строк (например, для фильтрации)

`sanitize_meta()` приводит произвольный `meta: dict` к безопасному виду

---

## `sanitize_meta(meta, list_sep=" / ") -> dict`

**Правила преобразования значений:**

- `None` -> поле пропускается
- `str/int/float/bool` -> сохраняются как есть
- `list` -> склеивается в строку через `list_sep`
- `dict` -> сериализуется в JSON-строку (`ensure_ascii=False`)
- прочие типы -> `str(v)`

Ключи приводятся к `str`

---

## Специальное поле: `section_path_str`

Если в исходном `meta` есть `section_path: list`, дополнительно добавляется:

- `section_path_str` — строка, склеенная через `list_sep`

Это удобно для:
- фильтрации по разделам,
- отображения “пути” раздела в логах/интерфейсе

---

## Пример

```python
from thalamus.ingest.meta_sanitize import sanitize_meta

meta = {
    "doc_id": "doc_abc",
    "section_path": ["Глава 1", "1.2 Состав"],
    "flags": ["A", "B"],
    "attrs": {"vendor": "acme", "rev": 2},
}

clean = sanitize_meta(meta)
```

Результат (примерно):

- `flags` станет строкой `"A / B"`
- `attrs` станет JSON-строкой
- появится `section_path_str = "Глава 1 / 1.2 Состав"`
