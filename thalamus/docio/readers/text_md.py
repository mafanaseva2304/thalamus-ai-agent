from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
from pathlib import Path
import re

from .base import Reader
from ...schemas.doc import ParseResult, TextBlock

@dataclass
class TextReader(Reader):
    name: str = "text"

    def can_handle(self, path: str) -> bool:
        return Path(path).suffix.lower() == ".txt"

    def parse(self, path: str) -> Optional[ParseResult]:
        try:
            raw = Path(path).read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return None
        
        raw = re.sub(r"\r\n?", "\n", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)

        blocks: List[TextBlock] = []
        for para in re.split(r"\n\s*\n", raw):
            para = (para or "").strip()
            if not para:
                continue
            blocks.append(TextBlock(page=1, text=para, is_heading=False))
        return ParseResult(text_blocks=blocks, tables=[])


@dataclass
class MarkdownReader(Reader):
    name: str = "markdown"

    def can_handle(self, path: str) -> bool:
        return Path(path).suffix.lower() in {".md", ".markdown"}

    def parse(self, path: str) -> Optional[ParseResult]:
        try:
            raw = Path(path).read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return None

        raw = re.sub(r"\r\n?", "\n", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)

        blocks: List[TextBlock] = []
        for para in re.split(r"\n\s*\n", raw):
            para = (para or "").strip()
            if not para:
                continue
            is_heading = para.lstrip().startswith("#")
            blocks.append(TextBlock(page=1, text=para, is_heading=is_heading))

        #TODO: добавить парсер таблиц из Markdown
        return ParseResult(text_blocks=blocks, tables=[])
