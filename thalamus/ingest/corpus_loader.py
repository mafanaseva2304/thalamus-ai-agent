from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, Iterable, List
import json
from ..schemas.ingest import ChunkRecord
from .id_canonical import chunk_id_from

_DEFAULT_KIND_ROUTING = {
    "text":            ["text", "title_if_heading"],
    "table":           ["text"],
    "formula":         ["text"],
    "formula_context": ["text"],
    "image_caption":   ["caption", "image", "ocr_if_any"],
    "image_context":   ["text"],
}

def _decide_kinds(meta: Dict[str, Any]) -> List[str]:
    mod = (meta or {}).get("modality") or "text"
    kinds = list(_DEFAULT_KIND_ROUTING.get(mod, ["text"]))
    return kinds

def _load_chunks_jsonl(path: Path) -> List[ChunkRecord]:
    out: List[ChunkRecord] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if "text" in obj and "meta" in obj:
                    text = str(obj["text"])
                    meta: Dict[str, Any] = dict(obj["meta"])
                    cid = chunk_id_from(text, meta)
                    out.append(ChunkRecord(id=cid, text=text, meta=meta, vector_kinds=_decide_kinds(meta)))
            except Exception:
                pass
    return out

def iter_doc_chunks(doc_out_dir: Path) -> Iterable[ChunkRecord]:
    fp = doc_out_dir / "chunks.jsonl"
    if not fp.exists():
        raise FileNotFoundError(fp)
    for ch in _load_chunks_jsonl(fp):
        yield ch

def iter_all_chunks(out_root: Path) -> Iterable[ChunkRecord]:
    for fp in sorted(out_root.glob("*/chunks.jsonl")):
        for ch in _load_chunks_jsonl(fp):
            yield ch
