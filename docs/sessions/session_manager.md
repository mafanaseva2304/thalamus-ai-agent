# SessionManager и DialogContext

## DialogContext

`DialogContext` хранит историю обменов:

```python
@dataclass
class DialogContext:
    session_id: str
    history: List[Dict[str, str]]  # [{"user": "...", "assistant": "..."}, ...]
    created_at: datetime
    last_active: datetime
```

### `add(user_message, assistant_response)`

Добавляет обмен и обновляет `last_active`

### `context_str(max_exchanges=5, max_chars=8000)`

Возвращает строку истории в формате:

```
Пользователь: ...
Ассистент: ...
```

Ограничения:

- берутся последние `max_exchanges` обменов
- затем строка обрезается “с начала” до `max_chars` символов

### `is_expired(ttl_seconds)`

Истина, если с момента `last_active` прошло больше `ttl_seconds`

## SessionManager

`SessionManager` хранит сессии в памяти процесса и защищает доступ `asyncio.Lock`

### `create_session() -> str`

Создает новую сессию и возвращает `session_id` (UUID)

### `get_session(session_id) -> Optional[DialogContext]`

Возвращает контекст, если он существует и не истек 
Если истек — удаляет и возвращает `None`

### `add_exchange(session_id, user_message, assistant_response) -> bool`

Добавляет обмен, если сессия существует и не истекла

### `delete_session(session_id) -> bool`

Удаляет сессию вручную

### Cleanup по расписанию

- `start_cleanup(interval_seconds=60)` запускает фоновую задачу очистки
- `stop_cleanup()` останавливает задачу
- `cleanup_expired()` удаляет все истекшие сессии

## Рекомендованный паттерн использования

1. Создать `session_id` через `create_session()`
2. На каждый запрос:
   - получить `ctx = await get_session(session_id)`
   - `dialog_context = ctx.context_str(...)` и передать в `RAGPipeline`
   - после ответа вызвать `add_exchange(session_id, user, assistant)`
