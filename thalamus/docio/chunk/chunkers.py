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
    формирует section_path на основе числовых заголовков 
        - сначала числовой префикс '1', '1.2', '2.3.4' (уровень по глубине номера)
        - если числового префикса нет — используем markdown-уровень (#, ##, ###) из meta.heading_level
    в path кладет очищенные заголовки без "#"
    не изменяет исходные блоки - возвращает новые экземпляры
    """
    path: List[str] = []
    out: List[TextBlock] = []
    for b in blocks:
        if b.is_heading:
            raw_text = b.text or ""
            clean_title = _MD_HASH_RE.sub("", raw_text).strip()
            level: Optional[int] = None
            
            m = _HEAD_NUM_RE.match(clean_title)
            if m:
                level = m.group(1).count(".") + 1

            if level is None:
                meta = getattr(b, "meta", None)
                if isinstance(meta, dict):
                    hl = meta.get("heading_level")
                    if isinstance(hl, int) and hl >= 1:
                        level = hl
            
            if level is not None:
                if len(path) >= level:
                    path = path[: level - 1]

            path.append(clean_title or raw_text)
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
