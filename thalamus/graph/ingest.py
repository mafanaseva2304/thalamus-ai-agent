from __future__ import annotations
from typing import Iterable
from .interfaces import GraphStore
from .ops import IngestMapping, upsert_from_ingest_meta
from ..schemas.doc import Chunk

def ingest_graph_from_chunks(
    chunks: Iterable[Chunk],
    store: GraphStore,
    mapping: IngestMapping = IngestMapping(),
) -> None:
    for ch in chunks:
        meta = ch.meta or {}
        upsert_from_ingest_meta(meta, store=store, mapping=mapping)
