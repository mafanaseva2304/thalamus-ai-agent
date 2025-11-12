import pytest
from dataclasses import dataclass
from typing import Dict, Any, List

from thalamus.pipelines.ingest import IngestPipeline
from thalamus.schemas.ingest import ChunkRecord

class FakeEmbeddings:
    def __init__(self):
        self.calls: List[List[str]] = []

    def embed_documents(self, docs: List[str]):
        self.calls.append(docs[:])
        return [[len(d)] for d in docs]
    
class FakeStore:
    def __init__(self):
        self.add_calls = []   # list of tuples (ids, docs, metas, embs)
        self.delete_calls = []  # list of ids batch
        self.fail_delete = False

    def add(self, ids, docs, metas, embs):
        assert len(ids) == len(docs) == len(metas) == len(embs)
        self.add_calls.append((list(ids), list(docs), list(metas), list(embs)))

    def delete(self, ids):
        self.delete_calls.append(list(ids))
        if self.fail_delete:
            raise RuntimeError("boom")

def _mk_chunks(n=5) -> List[ChunkRecord]:
    out = []
    for i in range(n):
        out.append(ChunkRecord(id=f"id-{i}", text=f"doc-{i}" * (i + 1), meta={"k": f"v{i}"}))
    return out

def test_ingest_pipeline_batches_and_counts():
    store = FakeStore()
    emb = FakeEmbeddings()
    pipe = IngestPipeline(store=store, embedder=emb, batch_size=2, upsert=False)

    chunks = _mk_chunks(5)
    total = pipe.run(chunks)

    assert total == 5
    # было 3 батча по размерам: 2,2,1
    assert [len(call[0]) for call in store.add_calls] == [2, 2, 1]
    # Embeddings вызывались по тем же батчам
    assert [len(docs) for docs in emb.calls] == [2, 2, 1]
    # delete не вызывался при upsert=False
    assert store.delete_calls == []

def test_ingest_pipeline_upsert_deletes_before_add():
    store = FakeStore()
    emb = FakeEmbeddings()
    pipe = IngestPipeline(store=store, embedder=emb, batch_size=3, upsert=True)

    chunks = _mk_chunks(4)
    total = pipe.run(chunks)

    assert total == 4
    # было 2 батча: 3 и 1
    assert [len(ids) for ids, *_ in store.add_calls] == [3, 1]
    # delete вызван перед add с теми же батчами
    assert store.delete_calls == [["id-0", "id-1", "id-2"], ["id-3"]]

def test_ingest_pipeline_delete_errors_are_swallowed():
    store = FakeStore()
    store.fail_delete = True  # delete бросит исключение, но пайплайн должен продолжить
    emb = FakeEmbeddings()
    pipe = IngestPipeline(store=store, embedder=emb, batch_size=10, upsert=True)

    chunks = _mk_chunks(3)
    total = pipe.run(chunks)

    assert total == 3
    # add все равно был вызван
    assert len(store.add_calls) == 1
    # delete упал, пайплайн не рухнул
    assert len(store.delete_calls) == 1

def test_ingest_pipeline_uses_sanitize_meta():
    store = FakeStore()
    emb = FakeEmbeddings()

    def sanitize(m: Dict[str, Any]) -> Dict[str, Any]:
        out = {}
        for k, v in m.items():
            out[k] = v.upper() if isinstance(v, str) else v
        out["added"] = "X"
        return out

    pipe = IngestPipeline(store=store, embedder=emb, batch_size=10, sanitize_meta=sanitize)

    chunks = [ChunkRecord(id="a", text="t", meta={"k": "v", "n": 1})]
    total = pipe.run(chunks)

    assert total == 1
    assert len(store.add_calls) == 1
    _ids, _docs, metas, _embs = store.add_calls[0]
    assert metas == [{"k": "V", "n": 1, "added": "X"}]

def test_ingest_pipeline_empty_iterable_returns_zero():
    store = FakeStore()
    emb = FakeEmbeddings()
    pipe = IngestPipeline(store=store, embedder=emb, batch_size=4)

    total = pipe.run([])
    assert total == 0
    assert store.add_calls == []
    assert emb.calls == []
