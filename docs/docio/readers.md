# Readers: парсинг документов (`thalamus.docio.readers`)

Из коробки доступны:
- **DoclingReader** — PDF → структурированная модель Docling + экспорт Markdown + извлечение таблиц через Docling
- **FitZReader** — PDF через PyMuPDF (текст), таблицы эвристикой через `pdfplumber`. Может использовать OCR-движок по странице
- **MarkdownReader** — `.md`/`.markdown`
- **TextReader** — `.txt`
- **DocxReader** — `.docx`

Базовый контракт:
```python
class Reader(Protocol):
    name: str
    def can_handle(self, path: str) -> bool: ...
    def parse(self, path: str) -> Optional[ParseResult]: ...
```
где `ParseResult` содержит `text_blocks: List[TextBlock]`, `tables: List[TableBlock]` (и в будущем — медиа/формулы)

## Получение стандартной цепочки

```python
from thalamus.docio.readers import get_readers
readers = get_readers(order="docling_then_fitz")  # или "fitz_then_docling"
for r in readers:
    if r.can_handle(path):
        res = r.parse(path)
        if res:
            break
```

## Добавление своего ридера (фабрика)

Рекомендуемый способ — зарегистрировать фабрику, которая вернет настроенный экземпляр:

```python
from thalamus.docio.readers import register_reader_factory, get_readers
from my_project.readers import JsonReader

register_reader_factory(lambda: JsonReader(config=...))
readers = get_readers()  # ваш ридер будет добавлен в конец цепочки
```

## Только свои ридеры

Если нужно использовать только кастомные ридеры:
```python
from thalamus.docio.readers import register_reader_factory, get_readers
register_reader_factory(lambda: MyReader(...))
custom_only = get_readers(include_default=False)
```
Или передайте конкретные инстансы напрямую в process_document(readers=[...]) — это обойдет реестр и дефолтную цепочку

## Контракт Reader

Любой ридер должен реализовать:
```python
class Reader(Protocol):
    name: str
    def can_handle(self, path: str) -> bool: ...
    def parse(self, path: str) -> Optional[ParseResult]: ...
```
Где `ParseResult` — список `TextBlock` и `TableBlock` и др.
