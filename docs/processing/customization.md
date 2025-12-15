# Кастомизация processing

---

## Свои reader-ы

```python
out_dir = process_document(
    "docs/file.myext",
    readers=[MyReader(), MarkdownReader(), TextReader()],
)
```

---

## Управление порядком встроенных reader-ов

```python
out_dir = process_document(
    "docs/file.pdf",
    reader_order="docling_then_fitz",
)
```

---

## OCR перед парсингом

```python
out_dir = process_document("scan.pdf", pre_ocr=True)
```

---

## Доменные метаданные (`base_meta`)

```python
out_dir = process_document(
    "manual.pdf",
    base_meta={
        "lang": "ru",
        "vendor": "acme",
        "model_id": "acme:xyz-1000",
        "installation_id": "GFU2",
        "doc_type": "manual",
    },
)
```

---

## Чанкинг

```python
out_dir = process_document(
    "manual.pdf",
    chunk_strategy="fixed",
    chunk_params={"chunk_size_chars": 1400, "overlap_chars": 150},
)
```

---

## Выходная папка

```python
out_dir = process_document("manual.pdf", out_folder="demo")
# out/demo/<slug>/
```
