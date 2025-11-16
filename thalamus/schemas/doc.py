from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Tuple

#TODO: при необходимости добавить CodeBlock ...

class ChunkType(str, Enum):
    TEXT    = "TEXT"
    TABLE   = "TABLE"
    FIGURE  = "FIGURE"     # общее: изображения/диаграммы/схемы
    FORMULA = "FORMULA"    # формулы (LaTeX/MathML/текстовые)
    PARAM   = "PARAM"
    HEADING = "HEADING"

BBox = Tuple[float, float, float, float]  # (x0, y0, x1, y1) в единицах PDF

@dataclass(slots=True)
class TableBlock:
    page: int
    caption: Optional[str]
    data: List[List[str]]
    bbox: Optional[BBox] = None
    meta: Dict = field(default_factory=dict)

@dataclass(slots=True)
class TextBlock:
    page: int
    text: str
    is_heading: bool = False
    section_path: List[str] = field(default_factory=list)
    bbox: Optional[BBox] = None
    meta: Dict = field(default_factory=dict)

@dataclass(slots=True)
class ImageBlock:
    page: int
    uri: Optional[str] = None         # путь/URL до сохраненного изображения (png/jpg/webp)
    caption: Optional[str] = None     # подпись под рис
    ocr_text: Optional[str] = None    # OCR по изображению
    bbox: Optional[BBox] = None
    width: Optional[int] = None
    height: Optional[int] = None
    md5: Optional[str] = None
    meta: Dict = field(default_factory=dict)

@dataclass(slots=True)
class FormulaBlock:
    page: int
    latex: Optional[str] = None
    mathml: Optional[str] = None
    as_text: Optional[str] = None       # если извлекли только текстовую форму
    img_uri: Optional[str] = None       # если сделали рендер формулы в png
    bbox: Optional[BBox] = None
    md5: Optional[str] = None
    meta: Dict = field(default_factory=dict)

@dataclass(slots=True)
class Chunk:
    chunk_id: str
    text: str
    meta: Dict

@dataclass(slots=True)
class ParseResult:
    text_blocks: List[TextBlock] = field(default_factory=list)
    tables: List[TableBlock] = field(default_factory=list)
    images: List[ImageBlock] = field(default_factory=list)
    formulas: List[FormulaBlock] = field(default_factory=list)

    def empty(self) -> bool:
        return not (self.text_blocks or self.tables or self.images or self.formulas)
