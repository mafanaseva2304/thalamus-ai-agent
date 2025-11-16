# Загрузка корпуса (`corpus_loader.py`)

## Чтение чанков одного документа

```python
from pathlib import Path
from thalamus.ingest.corpus_loader import iter_doc_chunks

doc_dir = Path("out/my_doc_slug")
for rec in iter_doc_chunks(doc_dir):
    # rec: ChunkRecord(id, text, meta)
    print(rec.id, rec.text[:60])
```

Ожидается наличие `out/<slug>/chunks.jsonl` (создается модулем `docio`/`processing`)

## Чтение всего корпуса
```python
from pathlib import Path
from thalamus.ingest.corpus_loader import iter_all_chunks

root = Path("out")
for rec in iter_all_chunks(root):
    ...
```
`iter_all_chunks(out_root)` рекурсивно обойдет все подпапки */chunks.jsonl

функция `_load_chunks_jsonl(path)` устойчиво пропускает битые/пустые строки
