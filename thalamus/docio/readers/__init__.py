from __future__ import annotations
from typing import List
from .base import Reader
from .pdf_docling import DoclingReader
from .pdf_fitz import FitZReader
from .text_md import TextReader, MarkdownReader
from .docx import DocxReader

__all__ = [
    "Reader", "DoclingReader", "FitZReader", "ChandraReader",
    "TextReader", "MarkdownReader", "DocxReader",
    "get_readers"
]

def get_readers(order: str = "docling_then_fitz") -> List[Reader]:
    if order == "docling_then_fitz":
        pdf_chain: List[Reader] = [DoclingReader(), FitZReader()]
    elif order == "fitz_then_docling":
        pdf_chain = [FitZReader(), DoclingReader()]
    else:
        pdf_chain = [DoclingReader(), FitZReader()]
    return pdf_chain + [MarkdownReader(), TextReader(), DocxReader()]

