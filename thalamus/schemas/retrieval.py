from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any, Optional, List

@dataclass(slots=True)
class Hit:
    id: str
    text: str
    meta: Dict[str, Any]
    score: float  # similarity score (0..1)
    vector: Optional[List[float]] = None  # эмбеддинг, по которому считался score