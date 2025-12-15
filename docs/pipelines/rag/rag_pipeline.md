# RAGPipeline

`RAGPipeline` — основной интерфейс «retrieval + prompt + LLM» для вопрос-ответа по документам

```python
@dataclass
class RAGPipeline:
    retriever: Retriever
    llm: ChatLLM
    prompt_builder: PromptBuilder = BasicPromptBuilder()

    max_context_chars: int = 10000
    include_asset_uris_in_prompt: bool = False
    default_retrieval_mode: str = "hybrid"  # ["mm"|"text"|"hybrid"|"images"|"none"]
    hybrid_alpha: float = 0.5

    refusal_threshold: Optional[float] = None
    min_confident_hits: int = 1
    refusal_phrases: List[str] = [...]
```

## Режимы retrieval

Параметр `retrieval_mode` определяет, какой метод `Retriever` будет вызван:

- `text` — `retriever.search_text(...)`
- `hybrid` — `retriever.search_text_hybrid(..., alpha=hybrid_alpha)`
- `images` — `retriever.search_visual(...)` (визуальный канал)
- `mm` — `retriever.search_mm(..., alpha=hybrid_alpha)` (text + visual)
- `none` — retrieval не выполняется, контекст пустой

Если `retrieval_mode` не задан, используется `default_retrieval_mode`

## Фильтры

Аргумент `filters` прокидывается в `Retriever` как `where`. Семантика фильтра зависит от реализации `VectorStore` (Weaviate/Qdrant/Chroma). Пайплайн трактует `filters` как opaque-словарь

## Уверенность и отказ

Если `refusal_threshold` задан, пайплайн делает короткое решение до вызова LLM:

- если `hits` пустой — сразу возвращает отказ
- иначе считает `confident_hits = {h | h.score >= refusal_threshold}`
- если `len(confident_hits) < min_confident_hits` — возвращает отказ
- иначе — строит промпт и вызывает LLM

Возврат отказа происходит без вызова `ChatLLM`

## Синхронный API

### `ask(...)`

```python
def ask(
    query: str,
    *,
    top_k: int = 5,
    filters: Optional[Dict[str, Any]] = None,
    dialog_context: Optional[str] = None,
    max_tokens: int = 512,
    retrieval_mode: Optional[str] = None,
) -> Dict[str, Any]:
```

Возвращает словарь:

- `query`: исходный запрос
- `answer`: ответ (или отказ)
- `context_used`: сколько `Hit` использовано для контекста
- `sources`: список источников в структурированном виде (см. `context_and_sources.md`)

## Streaming API

### `ask_stream(...)`

```python
async def ask_stream(...) -> AsyncGenerator[Dict[str, Any], None]
```

Последовательность событий:

1. `{"type": "sources", "data": sources}` — источники всегда отправляются первыми
2. если отказ: один `{"type": "chunk", "data": <refusal>}`, затем `{"type": "end", "data": None}`
3. иначе: поток `{"type": "chunk", "data": <text_piece>}` из `llm.astream(...)`
4. финал: `{"type": "end", "data": None}`

`session_id` передается в `llm.astream(...)` и используется LLM-клиентом для переиспользования HTTP-сессии

## Построение промпта

Контекст для LLM формируется так:

- из каждого `Hit` строится строка с тегом модальности
- эти строки объединяются через двойной перевод строки
- в `PromptBuilder.build_messages(...)` передаются:
  - `prompt` — исходный вопрос
  - `context` — собранный контекст
  - `dialog_context` — история диалога (если есть)
  - `max_context_chars` — бюджет для истории диалога
  - `extra` — служебные признаки (например, режим retrieval и наличие image-фрагментов)

Точный формат сообщений зависит от `PromptBuilder` (см. `docs/llm/prompts.md`)
