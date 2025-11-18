from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
import re

from .base import Reader
from ...schemas.doc import ParseResult, TextBlock, TableBlock

@dataclass
class DoclingReader(Reader):
    name: str = "docling"

    def can_handle(self, path: str) -> bool:
        return path.lower().endswith(".pdf")

    def parse(self, path: str) -> Optional[ParseResult]:
        try:
            from docling.document_converter import DocumentConverter
        except Exception:
            return None

        try:
            conv = DocumentConverter()
            conv_res = conv.convert(path)
            doc = conv_res.document

            # TODO: через doc.export_to_markdown(), теряются все структурированные сущности (figures, formulas, layout)
            # Для мультимодальной системы нужно:
            #   - пройтись по doc.sections / doc.elements,
            #   - собрать:
            #       * TextBlock с page, is_heading, section-path (если есть),
            #       * ImageBlock с page, caption, bbox, file_ref,
            #       * FormulaBlock с page, latex/MathML, inline/display, bbox,
            #       * TableBlock (как сейчас, но синхронизировать с текстом).

            md: str = doc.export_to_markdown() or ""
            text_blocks: List[TextBlock] = []
            for para in re.split(r"\n\s*\n", md):
                para = (para or "").strip()
                if not para:
                    continue
                is_heading = para.lstrip().startswith("#")
                text_blocks.append(TextBlock(page=1, text=para, is_heading=is_heading))

            tables: List[TableBlock] = []
            try:
                for t in getattr(doc, "tables", []) or []:
                    df = t.export_to_dataframe()
                    rows = df.values.tolist()
                    data = [[("" if x is None else str(x)) for x in row] for row in rows]
                    header = [str(c) for c in df.columns]
                    if header:
                        data.insert(0, header)
                    page = int(getattr(t, "page_no", 1) or 1)
                    cap = getattr(t, "caption", None)
                    tables.append(TableBlock(page=page, caption=cap, data=data))
            except Exception:
                pass

            # TODO: аналогично для doc.images / doc.figures / doc.formulas:
            #   - построить ImageBlock/FormulaBlock списки

            # TODO:прокинуть images/formulas в ParseResult,

            res = ParseResult(text_blocks=text_blocks, tables=tables)
            return None if res.empty() else res

        except Exception:
            return None
