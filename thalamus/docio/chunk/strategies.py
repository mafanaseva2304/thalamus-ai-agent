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

        # накапливаемое состояние чанка
        cur_text: str = ""
        cur_meta: Optional[Dict] = None
        cur_source_block_ids: List[str] = []
        cur_page_from: Optional[int] = None
        cur_page_to: Optional[int] = None
        cur_section_path: List[str] = []

        last_section_path: List[str] = []

        # pending-заголовок, который нужно один раз префиксовать
        pending_heading_text: Optional[str] = None
        pending_heading_section: List[str] = []
        pending_heading_block_id: Optional[str] = None

        def flush(force: bool = False) -> None:
            """
            сброс текущего чанка в список
            force=True — сброс без overlap (при смене секции, 
            перед заголовком, в конце документа)
            """
            nonlocal cur_text, cur_meta, cur_source_block_ids
            nonlocal cur_page_from, cur_page_to, cur_section_path

            text = (cur_text or "").strip()
            if not text:
                return

            meta_base = cur_meta or base_meta
            meta = meta_base | {
                "page_from": cur_page_from,
                "page_to": cur_page_to,
                "section_path": cur_section_path,
                "modality": "text",
                "source_block_ids": cur_source_block_ids[:],
            }
            # chunk_type из cur_meta, если он там есть, иначе TEXT
            if "chunk_type" not in meta:
                meta["chunk_type"] = ChunkType.TEXT.value

            chunks.append(_make_chunk(text, meta))

            if self.overlap_chars > 0 and not force:
                # хвост текста как overlap
                tail = text[-self.overlap_chars :]
                cur_text = tail
                # только последний блок как источник overlap-а
                if cur_source_block_ids:
                    cur_source_block_ids = [cur_source_block_ids[-1]]
                else:
                    cur_source_block_ids = []
            else:
                cur_text = ""
                cur_meta = None
                cur_source_block_ids = []
                cur_page_from = None
                cur_page_to = None
                cur_section_path = []

        for b in blocks:
            block_meta: Dict = base_meta | {
                "chunk_type": ChunkType.HEADING.value if b.is_heading else ChunkType.TEXT.value,
            }
            if getattr(b, "meta", None):
                for k, v in b.meta.items():
                    if k not in block_meta and v is not None:
                        block_meta[k] = v

            b_section = b.section_path or last_section_path
            if cur_text and b_section != last_section_path:
                flush(force=True)
            last_section_path = b_section[:]

            # heading: всегда отдельный чанк и разрыв текущего текста
            if b.is_heading:
                flush(force=True)
                heading_text = (b.text or "").strip()

                heading_meta: Dict = base_meta | {
                    "page_from": b.page,
                    "page_to": b.page,
                    "section_path": b_section,
                    "modality": "text",
                    "chunk_type": ChunkType.HEADING.value,
                    "source_block_ids": [b.block_id],
                }
                if getattr(b, "meta", None):
                    for k, v in b.meta.items():
                        if k not in heading_meta and v is not None:
                            heading_meta[k] = v

                # отдельный чанк с заголовком
                chunks.append(_make_chunk(heading_text, heading_meta))

                # запомним заголовок, чтобы префиксовать им первый текстовый чанк этой секции
                if heading_text:
                    pending_heading_text = heading_text
                    pending_heading_section = b_section[:]
                    pending_heading_block_id = b.block_id
                else:
                    pending_heading_text = None
                    pending_heading_section = []
                    pending_heading_block_id = None

                continue

            text = (b.text or "").strip()
            if not text:
                continue

            if not cur_text:
                cur_meta = block_meta
                cur_section_path = b_section[:]
                cur_page_from = b.page
                cur_page_to = b.page
            else:
                # расширить диапазон страниц, если блок выходит за текущие пределы
                if cur_page_from is None or b.page < cur_page_from:
                    cur_page_from = b.page
                if cur_page_to is None or b.page > cur_page_to:
                    cur_page_to = b.page

            # блок очень длинный — посекционный сплит (параграф/строка/слово)
            pieces: List[str] = [text]
            for sep in self.splits:
                next_pieces: List[str] = []
                for u in pieces:
                    u = u.strip()
                    if not u:
                        continue
                    if len(u) <= self.limit_chars:
                        next_pieces.append(u)
                    else:
                        next_pieces.extend([x for x in u.split(sep) if x])
                pieces = next_pieces

            # последовательно добавить куски в текущий чанк,
            # при переполнении — flush с overlap
            for piece in pieces:
                piece = piece.strip()
                if not piece:
                    continue

                if not cur_text and cur_meta is None:
                    cur_meta = block_meta
                    cur_section_path = b_section[:]
                    cur_page_from = b.page
                    cur_page_to = b.page
                    cur_source_block_ids = []

                    # если есть pending-заголовок для этой секции — префиксуем его
                    if pending_heading_text and b_section == pending_heading_section:
                        cur_text = pending_heading_text
                        if pending_heading_block_id:
                            cur_source_block_ids.append(pending_heading_block_id)
                        pending_heading_text = None
                        pending_heading_section = []
                        pending_heading_block_id = None

                # проверить переполнение лимита
                if cur_text and (len(cur_text) + 1 + len(piece) > self.limit_chars):
                    flush(force=False)
                    if not cur_text:
                        cur_meta = block_meta
                        cur_section_path = b_section[:]
                        cur_page_from = b.page
                        cur_page_to = b.page
                        cur_source_block_ids = []

                        # после мягкого flush-а заголовок уже точно не должен дублироваться,
                        # он либо уже вставлен, либо нет
                        # (pending_heading_* к этому моменту либо уже None, либо для другой секции)

                # добавить кусок в текущий буфер
                if cur_text:
                    cur_text = f"{cur_text} {piece}".strip()
                else:
                    cur_text = piece

                # обновить информацию по источникам и страницам
                if not cur_source_block_ids or cur_source_block_ids[-1] != b.block_id:
                    cur_source_block_ids.append(b.block_id)
                if cur_page_to is None or b.page > cur_page_to:
                    cur_page_to = b.page

        flush(force=True)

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
