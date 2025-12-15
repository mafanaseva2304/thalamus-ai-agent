# `thalamus.orchestration.base`

`BaseOrchestrator` — абстрактный базовый класс, задающий **общий протокол** оркестрации

Он фиксирует каркас вызова:

- `ask(...)` — синхронный вход: построить контекст -> выбрать план -> исполнить план
- `ask_stream(...)` — стриминговый вход: то же, но возвращает поток событий

Конкретный ассистент реализует доменную логику через методы:
- `extract_context(...)`
- `plan_execution(...)`
- `execute_plan(...)`
- `execute_plan_stream(...)`

## `ask(...)`

```python
ask(question, top_k=6, dialog_context=None, max_tokens=512, retrieval_mode=None) -> OrchestrationResult
```

Выполняет:
1. `ctx = extract_context(question, retrieval_mode=...)`
2. `plan = plan_execution(ctx)`
3. `return execute_plan(plan, top_k=..., dialog_context=..., max_tokens=...)`

Параметры:
- `top_k` — сколько кандидатов просить у retriever-слоя (если он используется)
- `dialog_context` — строка истории диалога (обычно из `SessionManager`)
- `max_tokens` — лимит генерации LLM
- `retrieval_mode` — внешний “helper” на режим поиска (прокидывается в `extract_context`)

## `ask_stream(...)`

```python
ask_stream(..., session_id=None) -> AsyncGenerator[Dict[str, Any], None]
```

Аналог `ask`, но вместо финального результата возвращает поток событий,
который формируется `execute_plan_stream(...)`

`session_id` обычно используется LLM-клиентом для переиспользования соединения/контекста

Минимальная рекомендация по формату событий:
- `{"type": "sources", "data": [...]}` (один раз до чанков)
- `{"type": "chunk", "data": "..."}` (много раз)
- `{"type": "end", "data": None}` (в конце)

## Абстрактные методы

### `extract_context(question, retrieval_mode=None) -> T`

Парсинг пользовательского вопроса в структурированный доменный контекст
Здесь происходит:
- нормализация текста,
- извлечение сущностей,
- определение предпочтительного режима поиска,
- подготовка полей для графовых фильтров

### `plan_execution(ctx) -> ExecutionPlan[T]`

Rule-based планировщик: выбирает `ExecutionKind` и прикладывает `ctx`  

### `execute_plan(plan, ...) -> OrchestrationResult[T]`

Исполнение выбранного режима в sync-режиме

### `execute_plan_stream(plan, ...) -> AsyncGenerator[Dict[str, Any], None]`

Исполнение в стриминговом режиме (события)
Внутри может вызывать `RAGPipeline.ask_stream(...)` или собственный event-loop

## Типизация

`BaseOrchestrator` — generic по типу контекста `T`, который должен наследоваться от `QueryContextBase`  
Это позволяет в реализации использовать свои поля контекста без `cast` и без потери типов
