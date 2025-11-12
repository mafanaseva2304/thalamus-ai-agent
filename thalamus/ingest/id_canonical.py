from __future__ import annotations
import re
from ..utils.hashing import hash_bytes_hex

_WS_RE = re.compile(r"\s+", re.UNICODE)

def canonicalize_text(s: str) -> str:
    # каноникализация: trim + collapse whitespace
    s = (s or "").strip().lower()
    s = _WS_RE.sub(" ", s)
    return s

def chunk_id_from_text(text: str) -> str:
    c = canonicalize_text(text)
    return "thid:" + hash_bytes_hex(c.encode("utf-8"))  # «thid:» — префикс пространства имен Thalamus
