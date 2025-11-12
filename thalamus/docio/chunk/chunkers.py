from __future__ import annotations
from typing import List, Dict
from dataclasses import replace
from razdel import sentenize
import re

from ...schemas.doc import TextBlock, Chunk, ChunkType
from ...config.settings import settings
from ...utils.ids import new_id

_WORD_RE = re.compile(r"\w+", flags=re.UNICODE)
_HEAD_NUM_RE = re.compile(r"^\s*(\d+(?:\.\d+)*)")

def _words_count(s: str) -> int:
    return len(_WORD_RE.findall(s))

def sectionize(blocks: List[TextBlock]) -> List[TextBlock]:
    """
    Создает иерархический section_path на основе числовых заголовков "1", "1.1", ...
    Не мутирует исходные блоки: возвращает новые
    """
    path: List[str] = []
    out: List[TextBlock] = []
    for b in blocks:
        if b.is_heading:
            m = _HEAD_NUM_RE.match(b.text)
            if m:
                level = m.group(1).count(".") + 1
                if len(path) >= level:
                    path = path[:level-1]
            path.append(b.text.strip())
        out.append(replace(b, section_path=path[:]))
    return out

def chunkize(blocks: List[TextBlock], base_meta: Dict) -> List[Chunk]:
    """
    Склейка предложений в окна [MIN..MAX] слов с overlap по предложениям
    Заголовки идут отдельными чанками типа HEADING
    """
    chunks: List[Chunk] = []
    cur_sents: List[str] = []
    cur_words = 0
    cur_meta: Dict = {}

    def flush():
        nonlocal cur_sents, cur_words, cur_meta
        if cur_sents:
            text = " ".join(cur_sents).strip()
            if text:
                chunks.append(Chunk(
                    chunk_id=new_id(),
                    text=text,
                    meta=(cur_meta | base_meta),
                ))
        cur_sents, cur_words, cur_meta = [], 0, {}

    for b in blocks:
        meta_here = {
            "page_from": b.page,
            "page_to": None,
            "section_path": b.section_path,
            "chunk_type": ChunkType.HEADING.value if b.is_heading else ChunkType.TEXT.value,
        }

        if b.is_heading:
            flush()
            chunks.append(Chunk(
                chunk_id=new_id(),
                text=b.text.strip(),
                meta=(base_meta | meta_here),
            ))
            continue

        sents = [s.text for s in sentenize(b.text)]
        for s in sents:
            w = _words_count(s)
            if cur_sents and (cur_words + w > settings.MAX_WORDS_PER_CHUNK):
                flush()
                # overlap — последние K предложений
                if settings.CHUNK_OVERLAP_SENTENCES > 0:
                    cur_sents = cur_sents[-settings.CHUNK_OVERLAP_SENTENCES:]
                    cur_words = _words_count(" ".join(cur_sents))
            cur_sents.append(s)
            cur_words += w
            cur_meta = meta_here

    flush()
    return chunks
