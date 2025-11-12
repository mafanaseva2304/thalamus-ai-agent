from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Tuple

#TODO: добавить типы для изображений, формул...

class ChunkType(str, Enum):
    TEXT = "TEXT"
    TABLE = "TABLE"
    FIGURE = "FIGURE"
    PARAM = "PARAM"
    HEADING = "HEADING"

@dataclass(slots=True)
class TableBlock:
    page: int
    caption: Optional[str]
    data: List[List[str]]
    bbox: Optional[Tuple[float, float, float, float]] = None
    meta: Dict = field(default_factory=dict)

@dataclass(slots=True)
class TextBlock:
    page: int
    text: str
    is_heading: bool = False
    section_path: List[str] = field(default_factory=list)

@dataclass(slots=True)
class Chunk:
    chunk_id: str
    text: str
    meta: Dict

@dataclass(slots=True)
class ParseResult:
    text_blocks: List[TextBlock] = field(default_factory=list)
    tables: List[TableBlock] = field(default_factory=list)

    def empty(self) -> bool:
        return not self.text_blocks and not self.tables
