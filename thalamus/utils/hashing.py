from __future__ import annotations
import hashlib

def hash_bytes_hex(data: bytes) -> str:
    try:
        import blake3  # type: ignore
        return blake3.blake3(data).hexdigest()
    except Exception:
        return hashlib.sha1(data).hexdigest()
