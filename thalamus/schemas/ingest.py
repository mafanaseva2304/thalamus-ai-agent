from __future__ import annotations
from dataclasses import dataclass
from typing import Dict

@dataclass(slots=True)
class ChunkRecord:
    id: str          # детерминированный chunk_id (см. id_canonical)
    text: str
    meta: Dict
