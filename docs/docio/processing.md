# Высокоуровневый пайплайн: `processing.document`

Основная функция — `process_document(...)`:

```python
from thalamus.processing.document import process_document

out_dir = process_document(
    path="/path/to/file.pdf",
    reader_order="docling_then_fitz",  # влияет на порядок PDF-ридеров
    pre_ocr=False,                      # использовать ocrmypdf перед чтением PDF
    out_folder=None,                    # подкаталог относительно settings.OUT_DIR
    base_meta={"lang": "ru"},           # попадёт в meta каждого чанка
    # readers=[MyReader(...)]           # если нужен явный список ридеров
)
```

Этапы внутри:
* Проверка файла, подготовка out/<slug>/
* (Опционально) ocrmypdf -> searchable PDF
* Перебор цепочки ридеров (get_readers(...) или явно переданные readers=[...]), первый успешный побеждает
* Сбор страниц -> удаление колонтитулов -> нормализация -> реконструкция абзацев
*  Маркировка заголовков по паттернам из settings.HEADING_PATTERNS
* sectionize -> chunkize (оконный алгоритм с overlap)
* Запись document.md, chunks.jsonl, tables/*.csv|.md, генерация config.json

## Смена заголовочных паттернов
```python
import re
from thalamus.processing import document as docmod

docmod._HEADING_RE = [re.compile(r"^ГЛАВА\\b", re.IGNORECASE)] # в тестах
# предпочтительнее менять THALAMUS_HEADING_PATTERNS через ENV
```

## Диагностика
* Если ни один ридер не смог распарсить документ — RuntimeError
* Для сложных PDF можно запускать с pre_ocr=True, чтобы облегчить работу ридерам


