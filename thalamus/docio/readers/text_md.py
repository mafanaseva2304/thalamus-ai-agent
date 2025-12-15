from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
from pathlib import Path
import re

from .base import Reader
from ...schemas.doc import ParseResult, TextBlock, ImageBlock, TableBlock, FormulaBlock


_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
_MD_IMAGE_RE = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<url>[^)]+)\)")
_INLINE_FORMULA_RE = re.compile(r"(?<!\$)\$(?P<inner>[^$]+?)\$(?!\$)")
_DISPLAY_FORMULA_RE = re.compile(r"\$\$(?P<inner>.+?)\$\$", re.DOTALL)


def _split_paragraphs(text: str) -> List[str]:
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    paras = [p.strip() for p in re.split(r"\n\s*\n", text)]
    return [p for p in paras if p]

def _parse_markdown_table(block: str) -> Optional[List[List[str]]]:
    """простой разбор markdown-таблицы:
      | col1 | col2 |
      | ---- | ---- |
      | a    | b    |
    return 2D массив строк или None
    """
    lines = [l.strip() for l in block.splitlines() if l.strip()]
    if len(lines) < 2:
        return None
    if not (lines[0].startswith("|") and "|" in lines[0]):
        return None
    # вторая строка — разделители?
    if not re.match(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?$", lines[1]):
        return None

    out: List[List[str]] = []
    for ln in lines:
        if not ("|" in ln):
            return None
        # убираем крайние |, делим
        row = [c.strip() for c in ln.strip("|").split("|")]
        out.append(row)
    return out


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

        blocks: List[TextBlock] = []
        for idx, para in enumerate(_split_paragraphs(raw)):
            # заголовки не определяем здесь — это plain text
            blocks.append(TextBlock(page=1, text=para, is_heading=False, meta={"para_idx": idx}))
        return ParseResult(text_blocks=blocks)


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

        text_blocks: List[TextBlock] = []
        images: List[ImageBlock] = []
        tables: List[TableBlock] = []
        formulas: List[FormulaBlock] = []

        idx = -1
        for para in _split_paragraphs(raw):
            idx += 1

            # display-формулы
            for m in _DISPLAY_FORMULA_RE.finditer(para):
                inner = (m.group("inner") or "").strip()
                if inner:
                    formulas.append(FormulaBlock(page=1, latex=inner, meta={"para_idx": idx}))

            # inline-формулы
            for m in _INLINE_FORMULA_RE.finditer(para):
                inner = (m.group("inner") or "").strip()
                if inner:
                    formulas.append(FormulaBlock(page=1, latex=inner, meta={"para_idx": idx}))

            #изображения
            for m in _MD_IMAGE_RE.finditer(para):
                alt = (m.group("alt") or "").strip()
                url = (m.group("url") or "").strip()
                images.append(ImageBlock(page=1, uri=url, caption=alt or None, meta={"para_idx": idx}))

            # таблицы
            maybe_table = _parse_markdown_table(para)
            if maybe_table:
                tables.append(TableBlock(page=1, caption=None, data=maybe_table, meta={"para_idx": idx}))

            # заголовки - определить уровни
            m = _HEADING_RE.match(para)
            if m:
                level = len(m.group(1))
                text = m.group(2).strip()
                text_blocks.append(TextBlock(page=1, text=para, is_heading=True,
                                             meta={"heading_level": level, "para_idx": idx}))
            else:
                text_blocks.append(TextBlock(page=1, text=para, is_heading=False,
                                             meta={"para_idx": idx}))

        return ParseResult(text_blocks=text_blocks, tables=tables, images=images, formulas=formulas)