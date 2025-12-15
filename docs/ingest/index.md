# `thalamus.ingest` — подготовка корпуса для индексации

`thalamus.ingest` отвечает за слой **между `processing` и `stores`**:

- читает артефакты `out/<doc_slug>/chunks.jsonl` из `thalamus.processing`
- нормализует/санитизирует метаданные под требования векторных сторов
- формирует **детерминированный `chunk_id`** (стабильный идентификатор чанка)
- выбирает **`vector_kinds`** (какие виды векторов/полей надо считать и хранить)

---

## Типовой поток использования

1) Прогонать документы через `processing` -> получить `out/<slug>/chunks.jsonl`  
2) `ingest` читает эти чанки и формирует `ChunkRecord` (id/text/meta/vector_kinds)  
3) `ChunkRecord` уходит в адаптер стораджа (`thalamus.stores.*`) и/или в pipeline ingest

---

## Состав модуля

- [`meta_sanitize.py`](meta.md) — `sanitize_meta()` приводит `meta` к примитивам/строкам
- [`id_canonical.py`](ids.md) — канонизация `text/meta` + детерминированный `chunk_id`
- [`corpus_loader.py`](loading.md) — чтение `chunks.jsonl` и выдача `ChunkRecord` итераторами

---

## Ключевые гарантии

- **Детерминированность:** при одинаковом `text` и “идентифицирующем подмножестве meta” `chunk_id` будет одинаковым
- **Безопасные метаданные:** `sanitize_meta()` выдает dict с примитивами и строками, который легко хранить/фильтровать
- **Маршрутизация `vector_kinds`:** для разных `modality` можно задавать разные наборы видов векторов
