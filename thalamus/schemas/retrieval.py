from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any

@dataclass(slots=True)
class Hit:
    id: str
    text: str
    meta: Dict[str, Any]
    score: float  # similarity score (0..1)
