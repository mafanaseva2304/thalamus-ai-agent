from __future__ import annotations
from typing import List, Sequence, Callable, Optional

from .base import Reader
from .pdf_docling import DoclingReader
from .pdf_fitz import FitZReader
from .text_md import TextReader, MarkdownReader
from .docx import DocxReader

__all__ = [
    "Reader",
    "DoclingReader",
    "FitZReader",
    "TextReader",
    "MarkdownReader",
    "DocxReader",
    "get_default_readers",
    "get_readers",
    "register_reader_factory",
]

# реестр фабрик читателей - можно добавить свои
_reader_factories: List[Callable[[], Reader]] = []

def register_reader_factory(factory: Callable[[], Reader]) -> None:
    """зарегистрировать фабрику Reader, который будет добавлен к цепочке
        from thalamus.docio.readers import register_reader_factory
        from my_project.readers import JsonReader
        register_reader_factory(lambda: JsonReader(...))
    """
    if factory not in _reader_factories:
        _reader_factories.append(factory)

def get_default_readers(order: str = "docling_then_fitz") -> List[Reader]:
    """набор ридеров Thalamus
    order:
        - "docling_then_fitz" (по умолчанию)
        - "fitz_then_docling"
        - любое другое -> Docling, потом FitZ
    """
    if order == "docling_then_fitz":
        pdf_chain: List[Reader] = [DoclingReader(), FitZReader()]
    elif order == "fitz_then_docling":
        pdf_chain = [FitZReader(), DoclingReader()]
    else:
        pdf_chain = [DoclingReader(), FitZReader()]
    return pdf_chain + [MarkdownReader(), TextReader(), DocxReader()]

def get_readers(
    order: str = "docling_then_fitz",
    include_default: bool = True,
) -> List[Reader]:
    """цепочка ридеров:
      * include_default=True  -> стандартные + зарегистрированные кастомные
      * include_default=False -> только зарегистрированные кастомные
    Регистрировать кастомные ридеры — через register_reader_factory()
    """
    readers: List[Reader] = []
    if include_default:
        readers.extend(get_default_readers(order))

    # кастомные из регистра
    readers.extend(factory() for factory in _reader_factories)
    return readers


