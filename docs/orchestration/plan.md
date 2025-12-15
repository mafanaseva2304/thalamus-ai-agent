# `thalamus.orchestration.plan`

Модуль описывает:

- **какой режим исполнения** выбран (перечисление `ExecutionKind`),
- **какой контекст** прикладывается к исполнению (контейнер `ExecutionPlan`)

## `ExecutionKind`

`ExecutionKind` — базовые режимы исполнения оркестратора

Значения:

- `RAG`  
  Классический пайплайн: retriever -> LLM (например, `RAGPipeline`)

- `GRAPH_ONLY`  
  Ответ строится только по графу (без ретривера/LLM, либо с минимальным LLM поверх результатов графа)

- `GRAPH_PLUS_RAG`  
  Граф используется, чтобы сузить область поиска (получить `filters` / список `doc_id` / `asset_id`),  
  после чего выполняется обычный RAG

- `LLM_ONLY`  
  LLM без внешних знаний (полезно для общих вопросов или когда storage недоступен)

- `AGENT`  
  Делегирование агентному пайплайну (tool-calls, MCP, интеграции)

## `ExecutionPlan[TContext]`

`ExecutionPlan` — решение планировщика (`plan_execution`):

- `kind: ExecutionKind` — выбранный режим
- `ctx: TContext` — структурированный контекст запроса (наследник `QueryContextBase`)
