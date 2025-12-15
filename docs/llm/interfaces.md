# ChatLLM

`ChatLLM` — протокол (интерфейс) чат-модели, с которой работает `RAGPipeline`

```python
class ChatLLM(Protocol):
    async def astream(
        messages: List[Dict[str, str]],
        *,
        max_tokens: int | None = None,
        session_id: str | None = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[str, None]: ...

    def generate(
        messages: List[Dict[str, str]],
        *,
        max_tokens: int | None = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> str: ...
```

## Сообщения

`messages` — список объектов вида:

```json
{"role": "system" | "user" | "assistant", "content": "..." }
```

На практике `BasicPromptBuilder` формирует два сообщения:

1) system — общий системный промпт  
2) user — объединенный текст с контекстом и вопросом

## `generate(...)`

Синхронный метод, который возвращает полный текст ответа

## `astream(...)`

Асинхронный генератор, который возвращает ответ частями (чанками)  

`session_id` может использоваться для переиспользования HTTP-сессии или других оптимизаций на стороне клиента

## `extra`

`extra` предназначен для расширенных параметров модели: temperature, top_p, stop и т.п.
**Конкретный набор ключей определяется реализацией клиента**
