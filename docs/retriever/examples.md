# Примеры использования

примеры, как можно использовать в ассистенте или сервисе

## 1 Текстовый поиск

```python
from thalamus.retriever.embedder import SentenceTransformerEmbeddings
from thalamus.retriever.retriever import Retriever

embedder = SentenceTransformerEmbeddings("intfloat/multilingual-e5-base")
retr = Retriever(store=store, embedder=embedder)

hits = retr.search_text("как настроить режим печи", top_k=8, where={"doc_id": "doc_..."} )
```

## 2 Гибридный поиск (BM25 + vectors)

```python
hits = retr.search_text_hybrid("клапан отбора проб", top_k=8, alpha=0.4)
```

## 3 Мультимодальный поиск (text + visual)

```python
from thalamus.retriever.embedder import MultiModalEmbeddings

mm = MultiModalEmbeddings.from_siglip(
    text_model="intfloat/multilingual-e5-base",
    siglip_model="google/siglip-so400m-patch14-384",
)

retr = Retriever(store=store, embedder=mm)

# вкл MMR и rerank
retr.enable_mmr = True
retr.mmr_lambda = 0.6
retr.reranker = CrossEncoderReranker("BAAI/bge-reranker-base")

hits = retr.search_mm("P&ID схема печи F-101", top_k=8, alpha=0.5)
```

## 4 Режим "images": текст -> визуальный индекс

```python
hits = retr.search_visual("схема подогревателя", top_k=8)
```

## 5 Поиск по изображению

```python
hits = retr.search_image("out/images/fig_3.png", top_k=8)
```

## 6 Настройка параметров качества

```python
retr.retrieval_oversampling = 3.0
retr.rerank_max_candidates = 40

retr.enable_length_penalty = True
retr.min_chars = 80
retr.length_ref_chars = 250
retr.heading_penalty = 0.4

retr.enable_mmr = True
retr.mmr_lambda = 0.55
retr.mmr_max_candidates = 30
```

