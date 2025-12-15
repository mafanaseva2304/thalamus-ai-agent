# `thalamus.orchestration.__init__`

Файл задает **публичный API** пакета `thalamus.orchestration`:  
он реэкспортирует основные типы, которые используются в ассистентах и внешних проектах

Экспортируются:

- `QueryContextBase` — базовый контекст запроса (см. `context.py`)
- `ExecutionKind`, `ExecutionPlan` — режим исполнения и контейнер плана (см. `plan.py`)
- `OrchestrationResult` — унифицированный ответ (см. `result.py`)
- `BaseOrchestrator` — абстрактный оркестратор (см. `base.py`)

Таким образом, в коде можно писать:

```python
from thalamus.orchestration import BaseOrchestrator, ExecutionPlan, ExecutionKind
```

не обращаясь к внутренним путям модулей
