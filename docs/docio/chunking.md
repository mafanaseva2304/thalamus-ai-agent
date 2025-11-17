
# Секционирование и чанкинг (`thalamus.docio.chunk.chunkers`)

Модуль реализует два ключевых шага:

## 1 `sectionize(blocks: List[TextBlock]) -> List[TextBlock]`

Формирует `section_path` для каждого `TextBlock` на основе **ранее помеченных** заголовков (`TextBlock.is_heading=True`) 
Поддерживается иерархия из числовых заголовков вида `1`, `1.1`, `2.3.4`
Если заголовок без нумерации — его текст добавляется как следующий уровень текущего пути
Функция **не мутирует** исходные блоки — возвращает новые `TextBlock` с заполненным `section_path: List[str]`

Пример:
```python
from thalamus.schemas.doc import TextBlock
from thalamus.docio.chunk.chunkers import sectionize

blocks = [
  TextBlock(page=1, text="1 Введение", is_heading=True),
  TextBlock(page=1, text="Общее описание", is_heading=False),
  TextBlock(page=1, text="1.1 Определения", is_heading=True),
]
out = sectionize(blocks)
assert out[1].section_path == ["1 Введение"]
assert out[2].section_path == ["1 Введение","1.1 Определения"]
```
Пометка, что «строка — заголовок», делается в пайплайне `process_document()` через `settings.USE_HEADINGS` и `settings.HEADING_PATTERNS`

## 2 `chunkize(blocks: List[TextBlock], base_meta: Dict, *, strategy: Optional[str]=None, params: Optional[Dict]=None) -> List[Chunk]`

Стратегия по умолчанию берётся из `settings.CHUNK_STRATEGY`. 
Доступно:
**A. Fixed-size (символьные окна)**
* Класс: `FixedSizeChunker`
* Параметры: `chunk_size_chars`, `overlap_chars`
* Каждый параграф режется на «куски» заданной длины с перекрытием
* Заголовки (`is_heading=True`) становятся отдельными чанками с `chunk_type="HEADING"`

```python
chunks = chunkize(
  sectionize(blocks),
  base_meta={"doc_title": "Manual", "lang": "ru"},
  strategy="fixed",
  params={"chunk_size_chars": 1400, "overlap_chars": 140},
)
```

**B. Recursive (каскадные разделители)**
* Класс: `RecursiveChunker`
* Параметры: `limit_chars`, `overlap_chars`, `splits` (по умолчанию: `["\n\n", "\n", " "]`)
* Для каждого параграфа пытаемся уложиться в лимит; если не получается, делим по очереди: параграф -> строка -> слово (или свои разделители)

```python
chunks = chunkize(
  sectionize(blocks),
  base_meta={"doc_title": "Manual"},
  strategy="recursive",
  params={"limit_chars": 1200, "overlap_chars": 120, "splits": ["\n\n", "\n", " "]},
)
```

**C. Semantic (TODO)**
* Класс: `SemanticChunker`
* План: разметка на предложения, эмбеддинги, слияние соседних предложений по косинусной близости (порог/квантиль), ограничение по `max_chars`, перекрытие `overlap_sents`
* Параметры (пока не используются): `sem_sent_emb_model`, `sim_threshold`, `sim_quantile`, `max_chars`, `overlap_sents`

```python
# TODO: будет активирован после реализации:
chunks = chunkize(
  sectionize(blocks),
  base_meta={"doc_title": "Manual"},
  strategy="semantic",
  params={"sim_quantile": 0.9, "max_chars": 1200, "overlap_sents": 1}
)
```

**Метаданные каждого чанка**
* `chunk_type: "HEADING"` или `"TEXT"` (заголовки всегда отдельным чанком)
* `page_from`: номер страницы, откуда взят текст чанка
* `section_path`: список заголовков от корня до текущего места
* все поля из `base_meta`
* `chunk_id` генерируется через `thalamus.utils.ids.new_id()` (стабильность/формат — настраивается реализацией)

