# OpenAIChatClient

`OpenAIChatClient` — OpenAI-совместимый HTTP-клиент, который поддерживает:

- синхронный `generate(...)`
- асинхронный streaming `astream(...)`
- опциональные persistent-сессии `aiohttp` по `session_id`

## Настройка

### Конструктор

```python
OpenAIChatClient(
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    headers: Optional[Dict[str, str]] = None,
)
```

### Переменные окружения

- `LLM_URL` — базовый URL (по умолчанию `http://127.0.0.1:11434/v1`)
- `LLM_MODEL` — имя модели (по умолчанию `gpt-3.5-turbo`)
- `OPENAI_API_KEY` — токен (если нужен провайдеру)

## Синхронная генерация

`generate(...)` отправляет POST:

- `POST {base_url}/chat/completions`
- JSON: `{ model, messages, stream: false, max_tokens?, ...extra }`

Возвращаемое значение — `choices[0].message.content`

## Streaming

`astream(...)` отправляет POST с `stream: true` и читает server-sent events (SSE)-поток
Из каждого события извлекается `choices[0].delta.content` и возвращается наружу как следующий чанк

### `session_id`

Если передан `session_id`, клиент:
- создает и кэширует `aiohttp.ClientSession` для этого id
- переиспользует соединение между запросами
- при ошибке закрывает сессию для этого `session_id`

Если `session_id` не задан — создается одноразовая `aiohttp.ClientSession` на время запроса
