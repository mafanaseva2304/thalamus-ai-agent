from __future__ import annotations
import re, json
from typing import Dict, Any
from ..utils.hashing import hash_bytes_hex

_WS_RE = re.compile(r"\s+", re.UNICODE)

def canonicalize_text(s: str) -> str:
    s = (s or "").strip().lower()
    s = _WS_RE.sub(" ", s)
    return s

def canonicalize_meta_for_id(meta: Dict[str, Any]) -> str:
    # только устойчивые поля, влияющие на идентичность чанка
    keys = ["doc_id", "chunk_type", "modality", "source_block_ids", "page_from", "page_to"]
    subset = {k: meta.get(k) for k in keys if meta.get(k) is not None}
    return json.dumps(subset, ensure_ascii=False, sort_keys=True)

def chunk_id_from(text: str, meta: Dict[str, Any]) -> str:
    ctext = canonicalize_text(text)
    cmeta = canonicalize_meta_for_id(meta)
    payload = (ctext + "||" + cmeta).encode("utf-8")
    return "thid:" + hash_bytes_hex(payload)
