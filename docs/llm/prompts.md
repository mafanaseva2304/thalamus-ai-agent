# PromptBuilder и BasicPromptBuilder

`PromptBuilder` отвечает за преобразование:

- вопроса пользователя (`prompt`)
- контекста из retrieval (`context`)
- истории диалога (`dialog_context`)

в список чат-сообщений `messages`

## Интерфейс PromptBuilder

```python
class PromptBuilder(Protocol):
    def build_messages(
        *,
        prompt: str,
        context: Optional[str],
        dialog_context: Optional[str],
        max_context_chars: int | None = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, str]]: ...
```

## BasicPromptBuilder

`BasicPromptBuilder` формирует два сообщения:

1) `{"role": "system", "content": system_prompt}`
2) `{"role": "user", "content": <assembled_text>}`

### User-content

User-content собирается из блоков:

- `[Служебная информация]` — если передан `extra`
- `[Контекст]` — если `context` не пустой
- `[История диалога]` — если `dialog_context` не пустой
- `[Вопрос]` — всегда

### Ограничение истории диалога

`BasicPromptBuilder` ограничивает только `dialog_context`, чтобы уложиться в `max_context_chars`:

- оценивается длина system + assembled blocks
- если история не помещается, она обрезается “с начала” по блокам, разделенным `\n\n`
- если длина задана нулевой, история отбрасывается полностью

### `extra`

`extra` предназначен для служебных подсказок модели. В RAG-пайплайне используются ключи:

- `retrieval_mode` — строка режима поиска
- `has_images` — в контексте есть image-фрагменты, помеченные `[IMG-*]`
