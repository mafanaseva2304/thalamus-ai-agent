from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List, Protocol
import re

from .base import Reader
from ...schemas.doc import ParseResult, TextBlock, TableBlock

class OcrEngine(Protocol):
    def page_text(self, pdf_path: str, page_index: int) -> str: ...

@dataclass
class FitZReader(Reader):
    name: str = "fitz"
    ocr: Optional[OcrEngine] = None

    def can_handle(self, path: str) -> bool:
        return path.lower().endswith(".pdf")

    def parse(self, path: str) -> Optional[ParseResult]:
        try:
            import fitz
        except Exception:
            return None

        text_blocks: List[TextBlock] = []
        try:
            with fitz.open(path) as doc:
                for i in range(len(doc)):
                    page = doc.load_page(i)
                    txt = page.get_text("text") or ""
                    if not txt.strip() and self.ocr is not None:
                        txt = self.ocr.page_text(path, i) or "" # OCR, если пусто
                    txt = re.sub(r"\r\n?", "\n", txt)
                    txt = re.sub(r"\n{3,}", "\n\n", txt)
                    if not txt.strip():
                        continue
                    for para in re.split(r"\n\s*\n", txt):
                        para = re.sub(r"[ \t]+", " ", (para or "").strip())
                        if not para:
                            continue
                        text_blocks.append(TextBlock(page=i + 1, text=para, is_heading=False))
        except Exception:
            return None

        tables: List[TableBlock] = []
        try:
            import pdfplumber  # type: ignore
            with pdfplumber.open(path) as pdf:
                for i, p in enumerate(pdf.pages, start=1):
                    settings_lines = {
                        "vertical_strategy": "lines",
                        "horizontal_strategy": "lines",
                        "snap_tolerance": 3,
                        "join_tolerance": 3,
                        "edge_min_length": 3,
                        "intersection_tolerance": 3,
                    }
                    tbs = p.extract_tables(table_settings=settings_lines) or []
                    if not tbs:
                        settings_text = {
                            "vertical_strategy": "text",
                            "horizontal_strategy": "text",
                            "snap_tolerance": 3,
                            "join_tolerance": 3,
                            "min_words_vertical": 2,
                            "min_words_horizontal": 1,
                            "text_tolerance": 2,
                        }
                        tbs = p.extract_tables(table_settings=settings_text) or []

                    for tb in tbs:
                        if not tb or len(tb) < 2:
                            continue
                        data = [[(c or "").strip() for c in row] for row in tb]
                        tables.append(TableBlock(page=i, caption=None, data=data))
        except Exception:
            pass

        res = ParseResult(text_blocks=text_blocks, tables=tables)
        return None if res.empty() else res
