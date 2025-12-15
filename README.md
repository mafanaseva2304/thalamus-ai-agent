# Thalamus

**Thalamus** — ядро для построения ассистентов, агентов и технических помощников

---

## Установка

Минимальная установка:

```bash
pip install -e .
```

Дополнительные компоненты:

```bash
# обработка документов (PDF/DOCX/MD/TXT, OCR, нормализация, чанкинг)
pip install -e ".[processing]"

# эмбеддинги и retrieval
pip install -e ".[retrieval]"

# CrossEncoder-reranker
pip install -e ".[reranker]"

# мультимодальное ядро (open-clip, текст+картинка)
pip install -e ".[mm]"

# LLM / transformers (локальные модели через HuggingFace)
pip install -e ".[generation]"

# векторные хранилища
pip install -e ".[chroma]"      # Chroma
pip install -e ".[qdrant]"      # Qdrant
pip install -e ".[weaviate]"    # Weaviate

# графовый слой (Parquet + YAML-профили)
pip install -e ".[graph]"

# сводные наборы
pip install -e ".[vectorstores]"   # Chroma + Qdrant + Weaviate
pip install -e ".[full]"           # processing + retrieval + vectorstores + graph + mm + generation
pip install -e ".[dev]"            # pytest, mypy, ruff, black и др.
```

> `torch` не входит в базовые зависимости: выбирайте нужный билд (CPU/GPU/CUDA/Metal) под свою платформу

---

## Структура и модули

ниже — краткий обзор основных модулей. Подробные примеры и схемы см. в документации проекта (docs/)

- **`thalamus.processing`** — чтение и нормализация документов (PDF/DOCX/MD/TXT), OCR, разбиение на чанки
- **`thalamus.ingest`** — загрузка корпусов (`*.jsonl`), детерминированные `chunk_id`, санитаризация метаданных
- **`thalamus.stores`** — единый интерфейс `VectorStore` и адаптеры для Chroma, Qdrant, Weaviate
- **`thalamus.retriever`** — эмбеддинги (sentence-transformers), поиск по векторному стору, опционально: reranker, доп. фильтрация, MMR
- **`thalamus.mm`** — мультимодальные эмбеддинги (текст/изображения) на базе `open-clip-torch`
- **`thalamus.llm`** — OpenAI‑совместимый LLM‑клиент, билдеры промтов и вспомогательные утилиты
- **`thalamus.pipelines`** — готовые пайплайны `IngestPipeline` и `RAGPipeline`
- **`thalamus.graph`** — граф знаний с Parquet‑backend, YAML‑профилями и утилитами запросов по графу
- **`thalamus.sessions`** — `SessionManager` для управления диалоговыми сессиями и их очисткой
- **`thalamus.orchestration`** — базовые блоки оркестратора: контекст -> план -> исполнение (sync/stream)
- **`thalamus.agent`** — агентный слой: инструменты, события, MCP-tool адаптер
- **`thalamus.schemas`** — общие схемы данных (ChunkRecord, Hit и др.) для обмена между модулями

---

## Документация

Полная документация с примерами использования, архитектурными диаграммами и best‑practices  
располагается в директории `docs/`

Рекомендуемый порядок знакомства:

1. Прочитать общий обзор в `docs/index.md`
2. RAG-пайплайн: `docs/pipelines/rag.md`
3. Граф знаний: `docs/graph/index.md`
4. LLM / prompts / streaming: `docs/llm/index.md`
5. Sessions (история диалога): `docs/sessions/index.md`
6. Orchestration / Agent: `docs/orchestration/index.md`, `docs/agent/index.md`
7. Vector stores: `docs/stores/index.md`
