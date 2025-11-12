from __future__ import annotations
import sys
import types
import math
import pytest
from typing import List

from thalamus.retriever.embedder import Embeddings, SentenceTransformerEmbeddings
from thalamus.retriever.reranker import Reranker, CrossEncoderReranker
from thalamus.retriever.retriever import Retriever
from thalamus.schemas.retrieval import Hit


class _Vec(list):
    def tolist(self):
        return list(self)

class _EncOut(list):
    def tolist(self):
        return [list(v) for v in self]

class _FakeSTModel:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.last_inputs = None
        self.last_kwargs = None

    def encode(self, inputs: List[str], **kwargs):
        self.last_inputs = list(inputs)
        self.last_kwargs = dict(kwargs)
        vecs = [_Vec([float(len(s)), math.sqrt(float(len(s)))]) for s in inputs]
        return _EncOut(vecs)

class _FakeCrossEncoder:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.last_pairs = None
        self.last_batch = None

    class _Scores(list):
        def tolist(self): return list(self)

    def predict(self, pairs, batch_size=32):
        self.last_pairs = list(pairs)
        self.last_batch = batch_size
        return self._Scores([float(len(p)) for (_q, p) in pairs])


def test_sentence_transformer_embeddings_document_and_query(monkeypatch):
    fake_pkg = types.SimpleNamespace(SentenceTransformer=_FakeSTModel)
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_pkg)

    emb = SentenceTransformerEmbeddings(model="intfloat/multilingual-e5-base")
    assert emb.model_name == "intfloat/multilingual-e5-base"
    assert isinstance(emb.model, _FakeSTModel)

    docs = ["hello", "world!!"]
    out_docs = emb.embed_documents(docs)
    assert isinstance(out_docs, list) and all(isinstance(v, list) for v in out_docs)
    # encode должен видеть уже префиксованные строки
    assert emb.model.last_inputs == ["passage: hello", "passage: world!!"]
    assert emb.model.last_kwargs.get("normalize_embeddings") is True
    assert emb.model.last_kwargs.get("show_progress_bar") is False
    # длины считаются по переданным в encode строкам (с префиксом)
    assert out_docs[0] == [float(len("passage: hello")), math.sqrt(len("passage: hello"))]  # [14.0, sqrt(14)]
    assert out_docs[1] == [float(len("passage: world!!")), math.sqrt(len("passage: world!!"))]  # [16.0, 4.0]

    q = "what?"
    out_q = emb.embed_query(q)
    assert isinstance(out_q, list)
    assert emb.model.last_inputs == ["query: what?"]
    assert emb.model.last_kwargs.get("normalize_embeddings") is True
    assert emb.model.last_kwargs.get("show_progress_bar") is False
    assert out_q == [float(len("query: what?")), math.sqrt(len("query: what?"))]  # [12.0, sqrt(12)]


def test_cross_encoder_reranker_orders_and_topk(monkeypatch):
    fake_pkg = types.SimpleNamespace(CrossEncoder=_FakeCrossEncoder)
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_pkg)

    rr = CrossEncoderReranker(model_name="BAAI/bge-reranker-base")
    assert isinstance(rr.model, _FakeCrossEncoder)

    query = "q"
    passages = ["a", "bbbb", "ccc"]
    order_full = rr.rerank(query, passages, top_k=None, batch_size=16)
    assert order_full == [1, 2, 0]
    assert rr.model.last_batch == 16
    assert rr.model.last_pairs == [(query, "a"), (query, "bbbb"), (query, "ccc")]

    order_top2 = rr.rerank(query, passages, top_k=2)
    assert order_top2 == [1, 2]


class _FakeEmb(Embeddings):
    def __init__(self):
        self.last_query = None

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [[0.0] * 2 for _ in texts]

    def embed_query(self, text: str) -> List[float]:
        self.last_query = text
        return [0.1, 0.2, 0.3]

class _FakeStore:
    def __init__(self, hits: List[Hit]):
        self._hits = hits
        self.last_q = None
        self.last_k = None
        self.last_where = None

    def query(self, q_emb, k: int, where=None):
        self.last_q = list(q_emb)
        self.last_k = k
        self.last_where = where
        return self._hits[:k]

class _FakeReranker(Reranker):
    def __init__(self, order):
        self.order = order
        self.last_query = None
        self.last_passages = None
        self.last_k = None

    def rerank(self, query: str, passages: List[str], top_k: int | None = None, batch_size: int = 32) -> List[int]:
        self.last_query = query
        self.last_passages = list(passages)
        self.last_k = top_k
        return self.order if top_k is None else self.order[:top_k]

def test_retriever_search_no_reranker():
    hits = [
        Hit(id="h1", text="p1", score=0.9, meta={"doc_title": "A"}),
        Hit(id="h2", text="p2", score=0.8, meta={"doc_title": "B"}),
        Hit(id="h3", text="p3", score=0.7, meta={"doc_title": "C"}),
    ]
    store = _FakeStore(hits)
    emb = _FakeEmb()
    r =  Retriever(store=store, embedder=emb, reranker=None)

    out = r.search("hello world", top_k=2, where={"plant": "X"})
    assert [h.id for h in out] == ["h1", "h2"]
    assert emb.last_query == "hello world"
    assert store.last_q == [0.1, 0.2, 0.3]
    assert store.last_k == 2
    assert store.last_where == {"plant": "X"}

def test_retriever_search_with_reranker_applies_order():
    hits = [
        Hit(id="h1", text="aaa", score=0.1, meta=None),
        Hit(id="h2", text="bbb", score=0.2, meta=None),
        Hit(id="h3", text="ccc", score=0.3, meta=None),
        Hit(id="h4", text="ddd", score=0.4, meta=None),
    ]
    store = _FakeStore(hits)
    emb = _FakeEmb()
    rr = _FakeReranker(order=[2, 1, 0])

    r = Retriever(store=store, embedder=emb, reranker=rr)
    out = r.search("q", top_k=3, where=None)

    assert [h.id for h in out] == ["h3", "h2", "h1"]
    assert rr.last_passages == ["aaa", "bbb", "ccc"]  # реранкер видит k=3 пассажа
    assert rr.last_query == "q"
    assert rr.last_k == 3
