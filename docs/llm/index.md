# llm

Раздел `thalamus.llm` задает минимальные интерфейсы для чат-модели и утилиты для сборки промпта

В текущем виде модуль покрывает:

- интерфейс `ChatLLM` (sync generate + async streaming)
- OpenAI-совместимый HTTP-клиент `OpenAIChatClient`
- билдер сообщений `PromptBuilder` и реализацию `BasicPromptBuilder`

## Файлы раздела

- `interfaces.md` — контракт `ChatLLM`
- `openai_client.md` — клиент OpenAI-compatible API
- `prompts.md` — правила сборки сообщений для LLM
