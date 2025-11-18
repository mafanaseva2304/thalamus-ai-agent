from __future__ import annotations
from typing import Dict, List, Optional
from dataclasses import replace
import re

from ...config.settings import settings
from ...schemas.doc import TextBlock, Chunk
from .strategies import Chunker, FixedSizeChunker, RecursiveChunker, SemanticChunker

#разметка иерархии секций
_HEAD_NUM_RE = re.compile(r"^\s*(\d+(?:\.\d+)*)")
_MD_HASH_RE  = re.compile(r"^\s*#{1,6}\s*")

def sectionize(blocks: List[TextBlock]) -> List[TextBlock]:
    """
    формирует section_path на основе числовых заголовков "1", "1.1", ...
    в path кладет очищенные заголовки без "#"
    не изменяет исходные блоки - возвращает новые экземпляры
    если заголовок без нумерации — добавляем его в текущий путь как новый уровень
    """
    path: List[str] = []
    out: List[TextBlock] = []
    for b in blocks:
        if b.is_heading:
            m = _HEAD_NUM_RE.match(b.text or "")
            if m:
                level = m.group(1).count(".") + 1
                if len(path) >= level:
                    path = path[:level - 1]
            # и для нумерованных, и для обычных заголовков фиксирует текст в path
            clean_title = _MD_HASH_RE.sub("", (b.text or "")).strip()
            path.append(clean_title)
        out.append(replace(b, section_path=path[:]))
    return out

# роутер стратегий чанкования
def build_chunker(strategy: Optional[str], params: Optional[Dict]) -> Chunker:
    s = (strategy or settings.CHUNK_STRATEGY or "recursive").lower()
    p = params or {}

    if s == "fixed":
        return FixedSizeChunker(
            chunk_size_chars=p.get("chunk_size_chars", settings.FIXED_CHUNK_SIZE_CHARS),
            overlap_chars=p.get("overlap_chars", settings.FIXED_CHUNK_OVERLAP_CHARS),
        )
    if s == "semantic":
        return SemanticChunker(
            sim_threshold=p.get("sim_threshold", settings.SEM_SIM_THRESHOLD),
            sim_quantile=p.get("sim_quantile", settings.SEM_SIM_QUANTILE),
            max_chars=p.get("max_chars", settings.SEM_MAX_CHARS),
            overlap_sents=p.get("overlap_sents", settings.SEM_OVERLAP_SENTS),
            embedder=p.get("embedder"),
        )
    # default — recursive
    return RecursiveChunker(
        limit_chars=p.get("limit_chars", settings.RECURSIVE_LIMIT_CHARS),
        overlap_chars=p.get("overlap_chars", settings.RECURSIVE_OVERLAP_CHARS),
        splits=p.get("splits", settings.RECURSIVE_SPLITS),
    )

def chunkize(blocks: List[TextBlock], base_meta: Dict,
             *, strategy: Optional[str] = None, params: Optional[Dict] = None) -> List[Chunk]:
    chunker = build_chunker(strategy, params)
    return chunker.chunkize(blocks, base_meta)
