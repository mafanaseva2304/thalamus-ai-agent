# Скоринг, fusion, MMR, penalties

Файл: `thalamus/retriever/retriever.py`

Этот документ описывает внутренние техники качества, которые применяются *после* получения списков `Hit` из стора

## 1 Oversampling

Retrieval почти всегда делает запрос с `k > top_k`, чтобы:
- компенсировать неточность выдачи стора
- дать место reranker/MMR
- улучшить стабильность fusion между каналами

`Retriever._calc_store_k(top_k)`:

- умножает `top_k` на `retrieval_oversampling` (по умолчанию `2.0`)
- ограничивает `retrieval_max_k`
- гарантирует `k >= top_k`

## 2 Length-aware penalty

Опция `enable_length_penalty` применяет корректировку `score`:

- слишком короткие куски могут быть выкинуты (`min_chars`)
- остальные получают коэффициент от `short_coeff` до `1.0` в зависимости от длины
- заголовки (`chunk_type=HEADING`) дополнительно штрафуются `heading_penalty`

Penalty применяется только для модальностей:
- `text`, `table`, `formula_context`
и не применяется для чисто визуального `image->image` поиска

## 3 Нормализация скоров каналов

При fusion разные каналы часто имеют разные распределения score

`_normalize_scores(scores, method)` поддерживает:
- `minmax` (по умолчанию) — приводит в диапазон `[0..1]` внутри канала
- `softmax` — нормирует как вероятности
- `none` — без нормализации

Если канал имеет одинаковые значения score, он не обнуляется: все элементы получают `1.0`

## 4 Fusion нескольких каналов

Функция `_merge_and_rerank(hits_groups, ...)`:

1. нормализует score внутри каждого канала (опционально)
2. умножает на `group_weight`
3. объединяет hits по ключу (id/thid/weaviate_uuid)
4. суммирует вклад по ключу -> fused score
5. опционально reranker
6. сортирует по fused score
7. опционально применяет MMR (глобально)

### Весовые схемы

- visual fusion: `weight_image` и `weight_mm_text`
- multimodal fusion: `weight_text_channel` и `weight_visual_channel`

## 5 Reranker

Если задан `reranker` и есть `query_text`:

- берется не больше `rerank_max_candidates` кандидатов
- считается порядок `reranker.rerank(query, passages)`
- выдача перестраивается по этому порядку

Рекомендуемая практика: reranker должен работать на ограниченном пуле (20–100)

## 6 MMR (Maximal Marginal Relevance)

MMR диверсифицирует выдачу, уменьшая дубликаты по смыслу (или по визуальному сходству), сохраняя релевантность

Алгоритм:
- предполагается, что входной список уже отсортирован по релевантности
- выбирается первый (самый релевантный)
- далее итеративно выбираются элементы, максимизирующие:

`lambda * relevance - (1 - lambda) * similarity_to_selected`

`similarity` считается как косинус между `Hit.vector`
Для работы MMR стор должен вернуть `vector` (`return_vectors=True`)

Применение MMR:
- `search_text`, `search_text_hybrid`, `search_image`, `search_visual` — локально (над одним итоговым списком)
- `search_mm` — глобально (после fusion text+visual)

Параметры:
- `enable_mmr`: включение
- `mmr_lambda`: баланс релевантность/диверсификация (0..1)
- `mmr_max_candidates`: сколько кандидатов отдавать в MMR (обычно 20–50)

