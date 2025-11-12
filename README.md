# Thalamus

**Thalamus** — библиотека для построения RAG-ассистентов: подготовка корпуса (парсинг/чанкинг — опционально), индексация в векторные хранилища, поиск (retrieval), OpenAI-совместимый LLM-клиент и готовые пайплайны (RAG/ingest). Библиотека **нейтральна к домену** и не тянет «тяжёлые» зависимости без явного запроса через extras.

---

## Возможности

* **Обработка документов (опционально):** чтение PDF/DOCX/MD/TXT, OCR, нормализация, разбиение на чанки
* **Индексация (ingest):** детерминированные `chunk_id`, санитаризация метаданных, батч-кодирование
* **Векторные хранилища:** адаптеры для **Chroma**, **Qdrant**, **Weaviate** (через единый интерфейс)
* **Retrieval:** эмбеддинги на `sentence-transformers`, необязательный reranker
* **LLM:** OpenAI-совместимый клиент (sync + streaming), аккуратный тримминг диалогового контекста
* **Пайплайны:** `RAGPipeline` (retrieve -> LLM), `IngestPipeline` (корпус -> embeddings -> vector store)
* **Сессии:** `SessionManager` с явным `start/stop_cleanup`, безопасный для чужих event-loop’ов

---

## Установка

Минимум (LLM-клиент и утилиты):

```bash
pip install -e .
```

Retrieval (эмбеддинги, без конкретного стора):

```bash
pip install -e ".[retrieval]"
```

С Chroma:

```bash
pip install -e ".[retrieval,chroma]"
```

Полный стек для локальной подготовки корпуса + Chroma:

```bash
pip install -e ".[full]"
```

Доступные extras:

* `processing` — парсинг/нормализация/ocr/разметка;
* `retrieval` — sentence-transformers + numpy + tqdm;
* `reranker` — CrossEncoder (sentence-transformers);
* `chroma` | `qdrant` | `weaviate` — конкретные векторные сторы;
* `vectorstores` — мета-набор: `chroma + qdrant + weaviate`;
* `full` — мета-набор: `processing + retrieval + reranker + chroma`

> Torch **не** включен в зависимости: выберите нужный билд (CPU/GPU/CUDA/Metal) под вашу среду

---

## Быстрый старт

### 1 Индексация (ingest) готовых чанков `.jsonl`

Формат строки в `chunks.jsonl`:

```json
{"id":"<local-id>","text":"...","meta":{"doc_id":"...","doc_version":"...","...": "..."}}
```

Пример:

```python
from thalamus.ingest.corpus_loader import load_chunks_jsonl
from thalamus.ingest.id_canonical import deterministic_chunk_id
from thalamus.ingest.meta_sanitize import sanitize_meta
from thalamus.schemas.ingest import ChunkRecord

from thalamus.retriever.embedder import SentenceTransformerEmbeddings
from thalamus.stores.chroma_store import ChromaStore
from thalamus.pipelines.ingest import IngestPipeline

# 1 читает jsonl и приводик к внутреннему виду
raw = load_chunks_jsonl("out/device_x/chunks.jsonl")
chunks = []
for obj in raw:
    text = obj["text"]
    meta = obj.get("meta", {})
    # детерминированный id на базе содержимого + (doc_id, doc_version)
    _id = deterministic_chunk_id(text=text, doc_id=meta.get("doc_id"), doc_version=meta.get("doc_version"))
    chunks.append(ChunkRecord(id=_id, text=text, meta=sanitize_meta(meta)))

# 2 поднимаем стор и эмбеддер
embedder = SentenceTransformerEmbeddings("intfloat/multilingual-e5-base")
store = ChromaStore(path=".chroma", collection="thalamus_demo")

# 3 запускает пайплайн индексации
pipeline = IngestPipeline(store=store, embedder=embedder, batch_size=128, upsert=False)
pipeline.run(chunks)
```

### 2 Поиск и RAG-ответ

```python
from thalamus.retriever.embedder import SentenceTransformerEmbeddings
from thalamus.stores.chroma_store import ChromaStore
from thalamus.retriever.retriever import Retriever
from thalamus.llm.openai_client import OpenAIChatClient
from thalamus.pipelines.rag import RAGPipeline

# Retrieval
embedder = SentenceTransformerEmbeddings("intfloat/multilingual-e5-base")
store = ChromaStore(path=".chroma", collection="thalamus_demo")
retriever = Retriever(store=store, embedder=embedder)

# LLM
# Читает переменные окружения LLM_URL/LLM_MODEL/OPENAI_API_KEY при необходимости
llm = OpenAIChatClient()

# RAG
rag = RAGPipeline(retriever=retriever, llm=llm)

result = rag.ask("Как выполнить калибровку датчика MOD-1022?", top_k=8)
print(result["answer"])
for s in result["sources"]:
    print(s["doc"], s["score"])
```

Streaming-вариант:

```python
import asyncio

async def main():
    async for evt in rag.ask_stream("Объясни процедуру поверки MOD-1022", top_k=6, session_id="demo"):
        if evt["type"] == "sources":
            print("Sources:", evt["data"])
        elif evt["type"] == "chunk":
            print(evt["data"], end="", flush=True)
        elif evt["type"] == "end":
            print("\n[done]")

asyncio.run(main())
```

### 3 Настройка кастомного system-prompt

```python
from thalamus.llm.prompts import BasicPromptBuilder
from thalamus.llm.openai_client import OpenAIChatClient
from thalamus.pipelines.rag import RAGPipeline

my_system = (
    "Новый промт, например: "
    "Ты технический ассистент для инженеров НПЗ"
    "Отвечай кратко, структурируй шаги и ссылки на источники"
)

llm = OpenAIChatClient()
prompt_builder = BasicPromptBuilder(system_prompt=my_system)
rag = RAGPipeline(retriever=retriever, llm=llm, prompt_builder=prompt_builder, max_context_chars=12000)
```

---

## Конфигурация

### Переменные окружения LLM

* `LLM_URL` — OpenAI-совместимый endpoint (`/v1/chat/completions`), по умолчанию `http://127.0.0.1:11434/v1` (Ollama)
* `LLM_MODEL` — имя модели на сервере (например, `qwen2.5:7b-instruct-q4_K_M`)
* `OPENAI_API_KEY` — если сервер требует авторизацию

### Выбор векторного стора

* **Chroma:** `ChromaStore(path=".chroma", collection="...")`
* **Qdrant:** `QdrantStore(url="http://localhost:6333", collection="...")`
* **Weaviate:** `WeaviateStore(url="http://localhost:8080", index="...", text_key="text")`

Все сторы реализуют единый интерфейс (добавление, удаление, поиск) — можно менять без переписывания пайплайнов

---

## Архитектура (модули)

* `processing/` — опциональная обработка документов (ридеры PDF/DOCX/MD/TXT, OCR, нормализация, chunking)
* `ingest/` — чтение корпуса (`*.jsonl`), детерминированные ID, санитаризация метаданных
* `stores/` — адаптеры Chroma/Qdrant/Weaviate
* `retriever/`
  * `embedder.py` — sentence-transformers (абстракция для эмбеддингов),
  * `retriever.py` — запросы в стор, сбор `Hit`ов,
  * `reranker.py` — CrossEncoder (опционально)
* `llm/` — `OpenAIChatClient` (sync/stream), безопасная работа с persistent-сессиями
* `pipelines/`
  * `ingest.py` — IngestPipeline,
  * `rag.py` — RAGPipeline (retrieve → LLM).
* `sessions/` — SessionManager (явный `start_cleanup()`/`stop_cleanup()`)
* `schemas/` — dataclass-объекты для обмена (ChunkRecord, Hit и пр.)

**Дизайн-принципы:**

* Никакой доменной логики (никаких `installation_id/pak_id/...`) — это задача приложения.
* «Тяжёлые» зависимости — только через extras.
* Чёткие интерфейсы и инъекция зависимостей (VectorStore, Embeddings, LLM).

---

## Детерминированные `chunk_id` (зачем и как)

Задачи:

* стабильная переиндексация (одинаковый текст -> одинаковый id)
* сравнимые бэкенды/версии стора на одном и том же корпусе

Подход по умолчанию: `chunk_id = sha1( doc_id | doc_version | sha1(text) )`

* `doc_id` и `doc_version` позволяют хранить несколько версий одного документа рядом;
* при желании можно подставить свой генератор id (интерфейс открыт)

---

## Тестирование

### Юнит-тесты (рекомендуемый минимум)

* `id_canonical` — одинаковые пробелы/регистры → одинаковый id
* `meta_sanitize` — списки/словари/None → корректная сериализация
* `ingest_pipeline` — батчинг и вызов методов стора (через мок)
* `rag_pipeline` — моки retriever/llm, проверка формата ответа и источников

Запуск:

```bash
pytest -q
```


## Дорожная карта

* Фабрики `make_store(kind=...)`, `make_llm(kind=...)` для ещё более простого старта
* Search-pipeline: retrieve-N -> rerank-M -> aggregate
* Хуки для интеграции с графами знаний (опционально, как расширение)
* Больше примеров и интеграционных тестов для Qdrant/Weaviate

