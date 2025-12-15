# Readers (`thalamus.docio.readers`)

Readers — это адаптеры источника -> `ParseResult`

---

## Интерфейс `Reader`

Файл: `thalamus/docio/readers/base.py`

```python
class Reader(ABC):
    name: str
    def can_handle(self, path: str) -> bool: ...
    def parse(self, path: str) -> ParseResult | None: ...
```

- `can_handle(path)` проверка расширения
- `parse(path)` должен:
  - прочитать файл,
  - распарсить в блоки,
  - вернуть `ParseResult` или `None` при ошибке

---

## `TextReader` (plain `.txt`)

Файл: `thalamus/docio/readers/text_md.py`

Поведение:
- читает файл `utf-8` (`errors="ignore"`)
- режет на параграфы по пустым строкам (`_split_paragraphs`)
- возвращает `TextBlock(page=1, is_heading=False, meta={"para_idx": i})` для каждого параграфа

Ограничения:
- заголовки не выделяются (это осознанно: plain text без структуры)

---

## `MarkdownReader` (`.md`, `.markdown`)

Файл: `thalamus/docio/readers/text_md.py`

### Какие элементы извлекаются
`MarkdownReader` извлекает несколько модальностей **из одного текста**:

1) **Формулы**
- display: `$$ ... $$` -> `FormulaBlock(latex=...)`
- inline: `$ ... $` -> `FormulaBlock(latex=...)`

2) **Изображения**
- `![alt](url)` -> `ImageBlock(uri=url, caption=alt or None)`

3) **Таблицы**
- простой парсер markdown-таблиц -> `TableBlock(data=2D list[str])`

4) **Заголовки**
- `# ...` -> `TextBlock(is_heading=True, meta={"heading_level": level})`

5) **Обычный текст**
- все остальное -> `TextBlock(is_heading=False)`

### Порядок обработки важен
Reader проходит по параграфам и в каждом параграфе:
- сначала ищет формулы,
- затем изображения,
- затем таблицы,
- затем заголовки/текстовый блок

Это значит:
- один и тот же параграф может породить **и** `FormulaBlock`, **и** `ImageBlock`, **и** `TextBlock`.
- таблица определяется, только если “параграф” целиком выглядит как markdown-таблица.

**Секционирование** делается отдельной функцией `sectionize()` после чтения (см. `docio.chunk`)

---

## Как добавить свой Reader

### Минимальный шаблон

```python
from dataclasses import dataclass
from thalamus.docio.readers.base import Reader
from thalamus.schemas.doc import ParseResult, TextBlock

@dataclass
class MyReader(Reader):
    name: str = "my"

    def can_handle(self, path: str) -> bool:
        return path.lower().endswith(".myext")

    def parse(self, path: str) -> ParseResult | None:
        # 1) распарсить
        # 2) собрать блоки
        return ParseResult(text_blocks=[TextBlock(page=1, text="...", is_heading=False)])
```

---

