# Ingest: из `out/<doc>/chunks.jsonl` в векторное хранилище

Модуль `thalamus.ingest` отвечает за:
- чтение чанков из результатов обработки (`out/<slug>/chunks.jsonl`);
- детерминированную генерацию идентификаторов чанков;
- нормализацию/уплощение метаданных перед записью в векторное хранилище;
- удобные генераторы для обхода одного документа и целого корпуса

Основные файлы:
- `thalamus/ingest/corpus_loader.py`
- `thalamus/ingest/id_canonical.py`
- `thalamus/ingest/meta_sanitize.py`
- `thalamus/schemas/ingest.py`

Типовые хранилища, с которыми легко интегрироваться:
- Chroma / Qdrant / Weaviate
- Milvus (в будущем)
