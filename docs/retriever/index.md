# thalamus.retriever

Модуль `thalamus.retriever` отвечает за **эмбеддинги**, **ранжирование** и **поиск** по векторному хранилищу через общий интерфейс `VectorStore`

Типичный путь данных:
1. `thalamus.processing` формирует `chunks.jsonl`
2. `thalamus.ingest` превращает чанки в `ChunkRecord` с детерминированными `id` и `vector_kinds`
3. `thalamus.pipelines.ingest.IngestPipeline` считает векторы по `vector_kinds` и пишет их в `VectorStore`
4. `thalamus.retriever.Retriever` делает поиск (text / hybrid / visual / multimodal), нормализует и объединяет каналы, опционально применяет rerank и/или MMR

## Содержание

- [Embeddings и VisualEmbeddings](embedder.md)
- [Reranker](reranker.md)
- [Retriever](retriever.md)
- [Скоринг, fusion, MMR, penalties](scoring.md)
- [Примеры использования](examples.md)

## Главные понятия

- **vector kind** — имя представления векторов (например: `text`, `title`, `caption`, `ocr`, `image`, `mm_text`)
- **named vectors** — режим стора, где один объект хранит несколько векторных представлений по именам (обычно: Weaviate/Qdrant)
  Если стор *single-vector*, то `vector_kind` игнорируется или передается как `None`
- **канал поиска** — отдельный запрос к стору по конкретному представлению (например `hybrid(text)` и `mm_text->image`), после чего результаты могут **сливаться** (fusion) и **переранжироваться**

