# Reranker

Файл: `thalamus/retriever/reranker.py`

Reranker — это *второй этап ранжирования* (после retrieval), который получает:

- исходный запрос `query`
- список кандидатов `passages` (обычно 20–100)
- возвращает индексы `passages` в порядке убывания релевантности

## Контракт

```python
class Reranker(ABC):
    def rerank(self, query: str, passages: List[str], top_k: Optional[int] = None, batch_size: int = 32) -> List[int]
```

## `CrossEncoderReranker`

Реализация на `sentence-transformers.CrossEncoder`

- По каждому кандидату считается score для пары `(query, passage)`
- Выдача сортируется по score (desc)

Пример:

```python
from thalamus.retriever.reranker import CrossEncoderReranker

rer = CrossEncoderReranker(model_name="BAAI/bge-reranker-base")
order = rer.rerank("как калибровать датчик?", ["текст1", "текст2"], top_k=10)
```

Рекомендация: использовать reranker только на ограниченном числе кандидатов (`rerank_max_candidates` в `Retriever`)

