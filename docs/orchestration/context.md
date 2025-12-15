# `thalamus.orchestration.context`

## `QueryContextBase`

`QueryContextBase` — базовый структурированный контекст запроса пользователя

Используется как контейнер для результата `extract_context(...)`:

- хранит исходный текст вопроса,
- хранит желательный режим ретривера (если он задан пользователем/каналом),
- содержит `metadata` для расширения без изменения базовых интерфейсов

### Поля

- `raw_question: str`  
  Исходный текст вопроса пользователя

- `preferred_mode: Optional[str] = None`  
  Предпочтительный режим поиска/ретривала. Типично:  
  `text | hybrid | images | mm | none` (строки согласованы с `RAGPipeline`/retriever-слоем)

- `metadata: Dict[str, Any] = {}`  
  Произвольные метаданные: `user_id`, `channel`, `project_id`, `locale`, флаги UI и т.п.

### Расширение в домене

Обычно ассистент определяет собственный контекст, добавляя доменные поля:

```python
from dataclasses import dataclass
from typing import Optional
from thalamus.orchestration import QueryContextBase

@dataclass
class SidPakContext(QueryContextBase):
    asset_id: Optional[str] = None
    model_id: Optional[str] = None
```

Важно: `BaseOrchestrator` параметризуется типом контекста, поэтому все методы остаются типобезопасными
