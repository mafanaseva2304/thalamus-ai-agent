# OCR (`thalamus.docio.ocr`)

OCR здесь не используется напрямую для полного считывания документа, делает PDF **поисковым**, добавляя текстовый слой

Файл: `thalamus/docio/ocr/ocrmypdf.py`

---

## `make_searchable_pdf(src_pdf, lang="rus+eng")`

```python
from thalamus.docio.ocr.ocrmypdf import make_searchable_pdf

out_pdf = make_searchable_pdf("scan.pdf", lang="rus+eng")
```

Поведение:
- проверяет, что файл существует
- создает временную директорию `tempfile.mkdtemp(prefix="ocrpdf_")`
- запускает CLI `ocrmypdf` с опциями:
  - `--language <lang>`
  - `--rotate-pages`
  - `--deskew`
  - `--clean-final`
  - `--optimize 3`
  - `--skip-text` (не трогать страницы, где текстовый слой уже есть)
- возвращает путь к файлу `*.searchable.pdf` в temp-директории

---

## Требования и окружение

Нужны:
- установленный `ocrmypdf` (как CLI)
- системные зависимости `ocrmypdf` (часто: tesseract, ghostscript и т.д.)

---

## Как обычно используется в пайплайне

Типичный сценарий:
1) Если PDF — скан: `make_searchable_pdf()`
2) Затем уже вызывать PdfReader на полученном файле (в `thalamus.processing`)
