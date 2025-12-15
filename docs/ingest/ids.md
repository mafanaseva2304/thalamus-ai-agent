# Детерминированные идентификаторы чанков (`id_canonical.py`)

## Цель

`chunk_id` должен быть:

- **стабильным** при повторной обработке,
- одинаковым для одного и того же чанка,
- независимым от случайных UUID.

Это позволяет:
- переиндексировать корпус без дублей,
- сопоставлять чанки между версиями стораджа,
- устойчиво хранить ссылки в QA/eval.

---

## `canonicalize_text(s: str) -> str`

Канонизация текста:
- `strip()`
- `lower()`
- схлопывание последовательностей whitespace в один пробел

---

## `canonicalize_meta_for_id(meta: dict) -> str`

В идентичность чанка включается только **устойчивое подмножество** метаданных:

- `doc_id`
- `chunk_type`
- `modality`
- `source_block_ids`
- `page_from`
- `page_to`

Берутся только ключи с `meta[k] is not None`

Результат сериализуется в JSON:
- `ensure_ascii=False`
- `sort_keys=True`

---

## `chunk_id_from(text: str, meta: dict) -> str`

1) `ctext = canonicalize_text(text)`  
2) `cmeta = canonicalize_meta_for_id(meta)`  
3) `payload = (ctext + "||" + cmeta).encode("utf-8")`  
4) `id = "thid:" + hash_bytes_hex(payload)`

Итог: строковый идентификатор вида `thid:<hex>`

---

## Пример

```python
from thalamus.ingest.id_canonical import chunk_id_from

cid = chunk_id_from(
    "  Pressure  is  10 bar  ",
    {
        "doc_id": "doc_abc",
        "chunk_type": "TEXT",
        "modality": "text",
        "page_from": 1,
        "page_to": 1,
        "source_block_ids": ["tb_1"],
    }
)
```

Повторный вызов с теми же (канонизируемыми) значениями вернет тот же `cid`.
