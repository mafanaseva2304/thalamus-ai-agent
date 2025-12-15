from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional

@dataclass(slots=True)
class ChunkRecord:
    id: str
    text: str
    meta: Dict
    # какие представления векторов считать для этого чанка (имена произвольны, но согласованы со стором/эмбеддером)
    vector_kinds: Optional[List[str]] = None  # e.g. ["text", "title"] or ["caption","image","ocr"]