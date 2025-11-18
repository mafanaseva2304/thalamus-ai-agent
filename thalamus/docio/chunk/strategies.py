from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol
import re

from ...schemas.doc import TextBlock, Chunk, ChunkType
from ...utils.ids import new_id

class Chunker(Protocol):
    def chunkize(self, blocks: List[TextBlock], base_meta: Dict) -> List[Chunk]: ...

def _make_chunk(text: str, meta: Dict, extra_meta: Optional[Dict] = None) -> Chunk:
    out_meta = dict(meta) if meta else {}
    if extra_meta:
        for k, v in extra_meta.items():
            if v is not None:
                out_meta[k] = v
    return Chunk(chunk_id=new_id(), text=(text or "").strip(), meta=out_meta)


### FixedSize
@dataclass
class FixedSizeChunker:
    chunk_size_chars: int
    overlap_chars: int = 100

    def chunkize(self, blocks: List[TextBlock], base_meta: Dict) -> List[Chunk]:
        chunks: List[Chunk] = []
        buf = ""
        last_meta: Dict = {}
        for b in blocks:
            base = base_meta | {
                "page_from": b.page,
                "page_to": b.page,
                "section_path": b.section_path,
                "chunk_type": ChunkType.HEADING.value if b.is_heading else ChunkType.TEXT.value,
                "modality": "text",
            }
            # вмерджить meta из блока (heading_level, para_idx и т.п.)
            if getattr(b, "meta", None):
                for k, v in b.meta.items():
                    if k not in base and v is not None:
                        base[k] = v

            if b.is_heading:
                if buf:
                    chunks.append(_make_chunk(buf, last_meta))
                    buf = ""
                chunks.append(_make_chunk(b.text, base))
                last_meta = base
                continue
            
            t = b.text
            i = 0
            while i < len(t):
                remain = self.chunk_size_chars - len(buf)
                take = t[i:i+remain]
                buf += take
                i += len(take)
                last_meta = base
                if len(buf) >= self.chunk_size_chars:
                    chunks.append(_make_chunk(buf, last_meta))
                    buf = buf[-self.overlap_chars:] if self.overlap_chars > 0 else ""
        if buf:
            chunks.append(_make_chunk(buf, last_meta))
        return chunks


### Recursive (paragraph/line/word-ish)
@dataclass
class RecursiveChunker:
    limit_chars: int
    overlap_chars: int
    splits: List[str]  # например ["\n\n","\n"," "]

    def chunkize(self, blocks: List[TextBlock], base_meta: Dict) -> List[Chunk]:
        chunks: List[Chunk] = []

        def emit(bucket: List[str], meta):
            if not bucket: 
                return
            text = " ".join(bucket).strip()
            if text:
                chunks.append(_make_chunk(text, meta))

        for b in blocks:
            base = base_meta | {
                "page_from": b.page,
                "page_to": b.page,
                "section_path": b.section_path,
                "chunk_type": ChunkType.HEADING.value if b.is_heading else ChunkType.TEXT.value,
                "modality": "text",
            }
            if getattr(b, "meta", None):
                for k, v in b.meta.items():
                    if k not in base and v is not None:
                        base[k] = v
            
            if b.is_heading:
                chunks.append(_make_chunk(b.text, base))
                continue

            units = [b.text]
            for sep in self.splits:
                next_units: List[str] = []
                for u in units:
                    if len(u) <= self.limit_chars:
                        next_units.append(u)
                    else:
                        next_units.extend([x for x in u.split(sep) if x])
                units = next_units

            bucket: List[str] = []
            cur = 0
            for u in units:
                if bucket and (cur + len(u) + 1) > self.limit_chars:
                    emit(bucket, base)
                    if self.overlap_chars > 0:
                        joined = " ".join(bucket)
                        tail = joined[-self.overlap_chars:]
                        bucket = [tail]
                        cur = len(tail)
                    else:
                        bucket, cur = [], 0
                bucket.append(u)
                cur += len(u) + 1
            emit(bucket, base)
        return chunks


### Semantic
@dataclass
class SemanticChunker:
    sim_threshold: Optional[float] = None
    sim_quantile: Optional[float] = 0.85
    max_chars: int = 1200
    overlap_sents: int = 1
    embedder: Optional[object] = None  # протокол с .encode(list[str])->np.ndarray

    def chunkize(self, blocks: List[TextBlock], base_meta: Dict) -> List[Chunk]:
        # TODO: реализовать:
        # разметку на предложения
        # эмбеддинги предложений
        # порог сходства (threshold/квантиль)
        # объединение соседей + ограничение по max_chars + overlap_sents
        raise NotImplementedError("SemanticChunker: implement embeddings-based grouping")
