from __future__ import annotations
import io
from typing import Protocol
from PIL import Image

class OcrEngine(Protocol):
    def page_text(self, pdf_path: str, page_index: int) -> str: ...

class TesseractOcrEngine:
    def __init__(self, lang: str, dpi: int):
        self.lang = lang
        self.dpi = dpi

    def page_text(self, pdf_path: str, page_index: int) -> str:
        try:
            import fitz  # pymupdf
            import pytesseract
            doc = fitz.open(pdf_path)
            page = doc.load_page(page_index)
            scale = self.dpi / 72.0
            mat = fitz.Matrix(scale, scale)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            txt = pytesseract.image_to_string(img, lang=self.lang)
            return (txt or "").strip()
        except Exception:
            return ""
