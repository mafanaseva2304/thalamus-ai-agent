from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
from pathlib import Path
import re

from .base import Reader
from ...schemas.doc import ParseResult, TextBlock, TableBlock

@dataclass
class DocxReader(Reader):
    name: str = "docx"

    def can_handle(self, path: str) -> bool:
        return Path(path).suffix.lower() == ".docx"

    def parse(self, path: str) -> Optional[ParseResult]:
        try:
            from docx import Document  # python-docx
        except Exception:
            return None

        try:
            doc = Document(path)
        except Exception:
            return None

        text_blocks: List[TextBlock] = []
        for p in doc.paragraphs:
            txt = (p.text or "").strip()
            if not txt:
                continue
            style = getattr(p.style, "name", "") or ""
            is_heading = style.lower().startswith("heading") or txt.lstrip().startswith("#")
            text_blocks.append(TextBlock(page=1, text=txt, is_heading=is_heading))

        tables: List[TableBlock] = []
        try:
            for t in doc.tables:
                data: List[List[str]] = []
                for row in t.rows:
                    cells = [re.sub(r"\s+", " ", (c.text or "").strip()) for c in row.cells]
                    data.append(cells)
                if data:
                    tables.append(TableBlock(page=1, caption=None, data=data))
        except Exception:
            pass

        res = ParseResult(text_blocks=text_blocks, tables=tables)
        return None if res.empty() else res
