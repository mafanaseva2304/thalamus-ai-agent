# pipelines.rag

Модуль `thalamus.pipelines.rag` объединяет retrieval и LLM в единый RAG-пайплайн:

- получает `query` и параметры retrieval (режим, фильтры, top_k)
- извлекает релевантные фрагменты (`Hit`) через `Retriever`
- собирает сообщения для чат-модели через `PromptBuilder`
- генерирует ответ через `ChatLLM` (синхронно или стримингом)
- возвращает ответ + источники в унифицированном формате

## Быстрая интеграция

```python
from thalamus.pipelines.rag import RAGPipeline
from thalamus.llm.openai_client import OpenAIChatClient
from thalamus.retriever.retriever import Retriever

retriever = Retriever(store=store, embedder=embedder, reranker=reranker)
llm = OpenAIChatClient(base_url="http://127.0.0.1:11434/v1", model="qwen2.5:7b-instruct")

rag = RAGPipeline(retriever=retriever, llm=llm)

res = rag.ask("Как устроен регулятор давления?", top_k=5, retrieval_mode="hybrid")
print(res["answer"])
for src in res["sources"]:
    print(src["doc"], src["page_from"], src["section"], src["score"])
```

## Что считается «контекстом»

В `RAGPipeline` контекст — это строка, собранная из `Hit`-ов. Каждый `Hit` получает тег по модальности:

- `[TEXT]` — обычный текстовый фрагмент
- `[TABLE]` — таблица или сериализованный фрагмент таблицы
- `[FORMULA]`, `[FORM-CTX]` — формула и контекст вокруг формулы
- `[IMG-CAP]`, `[IMG-CTX]` — подпись к изображению и текстовый контекст вокруг

Эта строка передается в `PromptBuilder` как поле `context`

## Файлы раздела
- `rag_pipeline.md` — API и поведение `RAGPipeline`
- `context_and_sources.md` — формат контекста и формат источников (sources)
