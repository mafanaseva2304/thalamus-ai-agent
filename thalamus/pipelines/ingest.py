from __future__ import annotations
from typing import Iterable, List, Callable, Dict, Any, Tuple, Optional
from dataclasses import dataclass

from ..schemas.ingest import ChunkRecord
from ..retriever.embedder import Embeddings
from ..stores.vector_base import VectorStore
from ..ingest.meta_sanitize import sanitize_meta as _default_sanitize

def _to_batches(xs: List, n: int):
    for i in range(0, len(xs), n):
        yield xs[i:i+n]

@dataclass
class IngestPipeline:
    store: VectorStore
    embedder: Embeddings
    batch_size: int = 64
    upsert: bool = False
    sanitize_meta: Callable[[Dict[str, Any]], Dict[str, Any]] = _default_sanitize
    assets_root: str | None = None      # если saved_uri относительный, указать корень ассетов

    def _prepare_fields(self, batch: List[ChunkRecord]) -> Tuple[List[str], List[str], List[Dict[str, Any]], List[List[str]]]:
        ids = [c.id for c in batch]
        docs = [c.text for c in batch]
        metas = [self.sanitize_meta(c.meta) for c in batch]
        kinds_per = [list(c.vector_kinds or ["text"]) for c in batch]
        return ids, docs, metas, kinds_per
    
    def _expand_kind(self, kind: str, text: str, meta: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
        """нормализация к реальным видам и выбирает payload для эмбеддинга"""
        # заголовок только если есть уровень
        if kind == "title_if_heading":
            lvl = meta.get("heading_level")
            if isinstance(lvl, int):
                return "title", text
            return None, None
        
        # OCR только если он есть
        if kind == "ocr_if_any":
            ocr = meta.get("ocr_text") or ""
            return ("ocr", ocr) if ocr.strip() else (None, None)
        
        # подпись к картинке (caption)
        if kind == "caption":
            cap = meta.get("caption") or text
            return "caption", cap
        
        # caption в мультимодальном пространстве (mm_text)
        if kind == "mm_text":
            cap = meta.get("caption") or text
            return "mm_text", cap
        
        if kind in ("text", "title", "ocr"):
            return kind, text if kind != "ocr" else (meta.get("ocr_text") or text)
        
        if kind == "image":
            saved_uri = meta.get("saved_uri")
            if not saved_uri:
                return None, None
            # нормализует относительный путь
            if self.assets_root and not saved_uri.startswith(("http://", "https://", "/")):
                saved_uri = f"{self.assets_root.rstrip('/')}/{saved_uri.lstrip('/')}"
            return "image", saved_uri
        
        # неизвестный вид — пропуск
        return None, None

    def run(self, chunks: Iterable[ChunkRecord]) -> int:
        buf: List[ChunkRecord] = list(chunks)
        if not buf:
            return 0
        
        total = 0
        for batch in _to_batches(buf, self.batch_size):
            ids, docs, metas, kinds_per = self._prepare_fields(batch)

            # сбор payload-ов по видам
            per_kind_payloads: Dict[str, List[Optional[str]]] = {}

            def _ensure_len(lst: List[Optional[str]], L: int):
                if len(lst) < L:
                    lst.extend([None] * (L - len(lst)))

            for i, kinds in enumerate(kinds_per):
                for kind in kinds:
                    k_real, payload = self._expand_kind(kind, docs[i], metas[i])
                    if not k_real:
                        continue
                    bucket = per_kind_payloads.setdefault(k_real, [])
                    _ensure_len(bucket, i)  # добить до текущего индекса
                    bucket.append(payload)
                # добить уже открытые виды до длины i+1
                for k in per_kind_payloads.keys():
                    _ensure_len(per_kind_payloads[k], i + 1)

            # эмбеддинги по видам
            vectors_by_kind: Dict[str, List[List[float]]] = {}
            for kind, payloads in per_kind_payloads.items():
                # payloads: List[Optional[str]] той же длины, что и batch
                if kind == "image":
                    # фильтруем отсутствующие пути (None — реализация стора может игнорировать)
                    paths = [(p if (p and isinstance(p, str)) else "") for p in payloads]
                    try:
                        vectors_by_kind[kind] = self.embedder.embed_image(paths)
                    except NotImplementedError:
                        print(f"NotImplementedError error in intest pipelines image")
                        continue
                elif kind in ("text", "title", "caption", "ocr", "mm_text"):
                    texts = [(p or "") for p in payloads]
                    vectors_by_kind[kind] = self.embedder.embed_kind(kind, texts)
                else:
                    # незнакомый вид — пропуск
                    continue

            if self.upsert:
                try:
                    self.store.delete(ids)
                except Exception:
                    pass

            # мультивекторная запись
            self.store.add_multivectors(ids, docs, metas, vectors_by_kind)
            total += len(batch)

        return total

