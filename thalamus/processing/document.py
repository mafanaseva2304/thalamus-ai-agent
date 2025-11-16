from __future__ import annotations
import re, json, subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Sequence

from ..config.settings import settings
from ..docio.readers import get_readers, Reader
from ..docio.normalize.cleaners import remove_headers_footers, dehyphenate, normalize_spaces
from ..docio.normalize.text_norm import normalize_text
from ..docio.chunk.chunkers import sectionize, chunkize
from ..docio.writers.writers import write_markdown, write_chunks_jsonl, write_tables
from ..schemas.doc import TextBlock, ParseResult

_HEADING_RE = [re.compile(p, re.IGNORECASE) for p in settings.HEADING_PATTERNS]

def _looks_like_heading(line: str) -> bool:
    s = (line or "").strip()
    return bool(s and any(r.match(s) for r in _HEADING_RE))

def slugify(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9_.\\-]+", "_", name)
    return name.strip("_").lower()

def _rebuild_blocks_from_pages(pages_order: List[int], pages_texts: List[str]) -> List[TextBlock]:
    blocks_clean: List[TextBlock] = []
    for i, page_num in enumerate(pages_order, start=0):
        for para in re.split(r"\n\s*\n", pages_texts[i]):
            para = normalize_spaces(dehyphenate(para))
            para = normalize_text(para)
            if para.strip():
                blocks_clean.append(TextBlock(page=page_num, text=para, is_heading=False))
    return blocks_clean

def process_document(
    path: str,
    *,
    readers: Sequence[Reader] | None = None,
    reader_order: str = "docling_then_fitz",
    pre_ocr: bool = False,
    out_folder: str | None = None,
    base_meta: Dict | None = None,
) -> Path:
    """
    Универсальная обработка одного документа
    Возвращает out/<slug>/ с:
      - document.md
      - chunks.jsonl
      - tables/*.csv|.md
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")

    doc_slug = slugify(p.stem)
    base = settings.OUT_DIR / (out_folder or "")
    out_dir = (base / doc_slug).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    src_for_parse = str(p)
    if pre_ocr and p.suffix.lower() == ".pdf":
        try:
            from ..docio.ocr.ocrmypdf import make_searchable_pdf
            src_for_parse = make_searchable_pdf(str(p), lang=settings.OCR_LANG)
        except (subprocess.CalledProcessError, FileNotFoundError):
            # тихо продолжаем без pre-OCR
            pass

    # если явно передан список readers — используем его и только его
    # иначе цепочка по настройкам Thalamus (get_readers)
    if readers is not None:
        readers_chain: List[Reader] = list(readers)
    else:
        readers_chain = get_readers(order=reader_order)

    result: ParseResult | None = None
    for r in readers_chain:
        if r.can_handle(src_for_parse):
            result = r.parse(src_for_parse)
            if result: break
    if not result:
        raise RuntimeError(f"Failed to parse: {p}")

    pages_idx: Dict[int, List[str]] = {}
    for b in result.text_blocks:
        pages_idx.setdefault(b.page, []).append(b.text)
    pages_order = sorted(pages_idx)
    pages_texts = ["\n".join(pages_idx[i]) for i in pages_order]
    pages_texts = remove_headers_footers(pages_texts)

    blocks_clean = _rebuild_blocks_from_pages(pages_order, pages_texts)

    for b in blocks_clean:
        b.is_heading = _looks_like_heading(b.text)

    blocks_struct = sectionize(blocks_clean)

    common_meta = {
        "doc_title": p.stem,
        "lang": base_meta.get("lang") if base_meta else None,
        "source_path": str(p.resolve()),
        "doc_slug": doc_slug,
    } | (base_meta or {})

    chunks = chunkize(blocks_struct, base_meta=common_meta)
    tables = result.tables or []

    write_markdown(out_dir, chunks)
    write_chunks_jsonl(out_dir, chunks)
    write_tables(out_dir, tables)

    manifest = {
        "source_path": str(p.resolve()),
        "doc_slug": doc_slug,
        "reader_order": reader_order,
        "pre_ocr": pre_ocr,
        "out_folder": out_folder,
        "chunking": {
            "min_words": settings.MIN_WORDS_PER_CHUNK,
            "max_words": settings.MAX_WORDS_PER_CHUNK,
            "overlap_sentences": settings.CHUNK_OVERLAP_SENTENCES,
        },
        "generated_at": datetime.now().isoformat(),
        "base_meta": base_meta or {},
        "readers_override": [getattr(r, "name", r.__class__.__name__) for r in readers_chain],
    }
    (out_dir / "config.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return out_dir
