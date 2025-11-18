from __future__ import annotations
import re, json, subprocess, shutil, hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Sequence, Optional, Tuple

from ..config.settings import settings
from ..docio.readers import get_readers, Reader
from ..docio.normalize.cleaners import remove_headers_footers, dehyphenate, normalize_spaces
from ..docio.normalize.text_norm import normalize_text
from ..docio.chunk.chunkers import sectionize, chunkize
from ..docio.writers.writers import write_markdown, write_chunks_jsonl, write_tables, write_markdown_from_blocks
from ..schemas.doc import (
    TextBlock, TableBlock, ImageBlock, FormulaBlock, ParseResult,
    Chunk, ChunkType
)
from ..utils.ids import new_id

def _looks_like_heading(line: str) -> bool:
    if not settings.USE_HEADINGS:
        return False
    s = (line or "").strip()
    patterns = settings.HEADING_PATTERNS or []
    return bool(s and any(re.compile(p, re.IGNORECASE).match(s) for p in patterns))

def slugify(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9_.\\-]+", "_", name)
    return name.strip("_").lower()

def _compute_doc_id(p: Path) -> str:
    """ doc_id: путь + размер + mtime """
    st = p.stat()
    h = hashlib.md5()
    h.update(str(p.resolve()).encode("utf-8"))
    h.update(str(st.st_size).encode("utf-8"))
    h.update(str(int(st.st_mtime)).encode("utf-8"))
    return f"doc_{h.hexdigest()[:16]}"

def _ensure_block_ids(doc_id: str, result: ParseResult) -> None:
    """назначает block_id/doc_id всем блокам, если reader их не выставил"""
    def ensure_one(prefix: str, block) -> None:
        if not getattr(block, "block_id", None):
            setattr(block, "block_id", f"{prefix}_{new_id()}")
        if not getattr(block, "doc_id", None):
            setattr(block, "doc_id", doc_id)

    for b in result.text_blocks:
        ensure_one("tb", b)
    for b in result.tables:
        ensure_one("tab", b)
    for b in result.images:
        ensure_one("ib", b)
    for b in result.formulas:
        ensure_one("fb", b)

def _group_text_by_page(blocks: List[TextBlock]) -> Tuple[List[int], List[str], Dict[int, List[TextBlock]]]:
    """returns:
      - pages_order (отсортированный список страниц),
      - pages_texts (строки, объединенные по страницам),
      - page_to_blocks (исходные TextBlock по страницам, в исходном порядке)
    """
    page_to_blocks: Dict[int, List[TextBlock]] = {}
    for b in blocks:
        page_to_blocks.setdefault(b.page, []).append(b)
    pages_order = sorted(page_to_blocks)
    pages_texts = ["\n\n".join(tb.text for tb in page_to_blocks[i]) for i in pages_order]
    return pages_order, pages_texts, page_to_blocks

def _rebuild_blocks_from_pages(pages_order: List[int], pages_texts: List[str]) -> List[TextBlock]:
    """
    cтроит чистые TextBlock после remove_headers_footers/dehyphenate/normalize_spaces/normalize_text
    исходные block_id не сохраняет — это новый текстовый поток; назначаются позже
    """
    blocks_clean: List[TextBlock] = []
    for i, page_num in enumerate(pages_order, start=0):
        for para in re.split(r"\n\s*\n", pages_texts[i]):
            para = normalize_spaces(dehyphenate(para))
            para = normalize_text(para)
            if para.strip():
                blocks_clean.append(TextBlock(page=page_num, text=para, is_heading=False))
    return blocks_clean

def _propagate_sections_to_non_text(
    text_blocks_struct: List[TextBlock],
    tables: List[TableBlock],
    images: List[ImageBlock],
    formulas: List[FormulaBlock],
) -> None:
    """
    для таблиц/изображений/формул переносит ближайший актуальный section_path
    (по странице и порядку). последний виденный section_path на странице
    """
    last_section_by_page: Dict[int, List[str]] = {}
    for tb in text_blocks_struct:
        if tb.section_path:
            last_section_by_page[tb.page] = tb.section_path[:]

    def apply_section(blocks):
        for b in blocks:
            if not b.section_path:
                b.section_path = last_section_by_page.get(b.page, [])

    apply_section(tables)
    apply_section(images)
    apply_section(formulas)

def _make_mm_chunk(
    *,
    doc_id: str,
    text: str,
    source_block_id: str,
    page: int,
    section_path: List[str],
    modality: str,
    chunk_type: ChunkType,
    base_meta: Dict,
    extra_meta: Optional[Dict] = None,
) -> Chunk:
    meta = base_meta | {
        "doc_id": doc_id,
        "page_from": page,
        "page_to": page,
        "section_path": section_path,
        "modality": modality,
        "chunk_type": chunk_type.value,
        "source_block_ids": [source_block_id],
    }
    if extra_meta:
        for k, v in extra_meta.items():
            if v is not None:
                meta[k] = v
    return Chunk(chunk_id=new_id(), text=(text or "").strip(), meta=meta)

def _ensure_dirs(out_dir: Path) -> Dict[str, Path]:
    return {
        "images": out_dir / "images",
        "formulas": out_dir / "formulas",
        "tables": out_dir / "tables",
    }

def _maybe_copy_asset(src_uri: Optional[str], dst_dir: Path, *, source_doc_path: Path) -> Optional[str]:
    """обертка над _resolve_and_copy_asset: скопировать ассет в dst_dir и
    вернуть относительное имя файла (например 'image.png'), иначе None
    """
    return _resolve_and_copy_asset(source_doc_path, src_uri, dst_dir)

def _resolve_and_copy_asset(source_doc_path: Path, src_uri: Optional[str], dst_dir: Path) -> Optional[str]:
    """разрешение пути ассета для любых reader-ов:
    - как есть (если абсолютный/относительный от каталога документа),
    - <doc_dir>/images/<basename>,
    - <doc_dir>/<basename>
    copy в dst_dir. return относительное имя ('images/foo.png') или None
    HTTP(S) ссылки не копируем, но верхний код может сохранить оригинальную ссылку в meta.saved_uri
    """
    if not src_uri:
        return None
    try:
        # кандидат 1: относительный к документу или абсолютный
        doc_dir = source_doc_path.parent
        candidates = []
        p_rel = (doc_dir / src_uri)
        candidates.append(p_rel)
        name = Path(src_uri).name
        candidates.append(doc_dir / "images" / name)
        candidates.append(doc_dir / name)

        # уникализация
        seen = set(); uniq = []
        for c in candidates:
            if c not in seen:
                uniq.append(c); seen.add(c)

        for cand in uniq:
            if cand.exists() and cand.is_file():
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst = dst_dir / cand.name
                if str(cand.resolve()) != str(dst.resolve()):
                    shutil.copy2(cand, dst)
                return dst.name
        # внешние URL — не копируем
        if str(src_uri).lower().startswith(("http://", "https://")):
            return None
    except Exception:
        return None
    return None

def _nearest_text_context_by_para_idx(text_blocks_struct: List[TextBlock], obj_meta: Dict, max_chars: int = 800) -> str:
    """
    если reader проставил meta.para_idx — взять соседние абзацы по индексу
    иначе вернет "" (пусть вызывающий код сделает fallback по странице)
    """
    para_idx = obj_meta.get("para_idx")
    if para_idx is None:
        return ""
    # Собираем map para_idx -> text для нетитульных блоков
    pairs = [(tb.meta.get("para_idx"), tb.text)
             for tb in text_blocks_struct if not tb.is_heading and isinstance(tb.meta, dict)]
    pairs = [(i, t) for (i, t) in pairs if i is not None]
    if not pairs:
        return ""
    pairs.sort(key=lambda x: x[0])
    idxs = [i for i, _ in pairs]
    if para_idx in idxs:
        k = idxs.index(para_idx)
        bucket = []
        if k - 1 >= 0: bucket.append(pairs[k - 1][1])
        bucket.append(pairs[k][1])
        if k + 1 < len(pairs): bucket.append(pairs[k + 1][1])
        ctx = " ".join(bucket).strip()
        return ctx[:max_chars]
    return ""

def _nearest_text_context_page(text_blocks_struct: List[TextBlock], page: int, max_chars: int = 800) -> str:
    """
    Fallback: если нет para_idx — возьмет 3 абзаца (середина-1, середина, середина+1) на странице
    """
    same_page = [tb for tb in text_blocks_struct if tb.page == page and not tb.is_heading]
    if not same_page:
        return ""
    i = len(same_page) // 2
    bucket = []
    if i - 1 >= 0: bucket.append(same_page[i - 1].text)
    if i < len(same_page): bucket.append(same_page[i].text)
    if i + 1 < len(same_page): bucket.append(same_page[i + 1].text)
    ctx = " ".join(bucket).strip()
    return ctx[:max_chars]

def _normalize_block_text_inplace(b: TextBlock) -> None:
    """нормализует текст блока на месте, сохраняя meta/is_heading/para_idx"""
    t = normalize_spaces(dehyphenate(b.text))
    t = normalize_text(t)
    b.text = t

def process_document(
    path: str,
    *,
    readers: Sequence[Reader] | None = None,
    reader_order: str = "docling_then_fitz",
    pre_ocr: bool = False,
    out_folder: str | None = None,
    base_meta: Dict | None = None,
    chunk_strategy: Optional[str] = None,          # "fixed" | "recursive" | "semantic"
    chunk_params: Optional[Dict] = None,           # dict с параметрами под стратегию
) -> Path:
    """
    мультимодальная обработка одного документа
    return out/<slug>/ с:
      - document.md
      - chunks.jsonl
      - tables/*.csv|.md
      - images/* (если копирование ассетов возможно)
      - formulas/* (если есть рендеры формул)
      - config.json
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")

    doc_slug = slugify(p.stem)
    base = settings.OUT_DIR / (out_folder or "")
    out_dir = (base / doc_slug).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    folders = _ensure_dirs(out_dir)

    src_for_parse = str(p)
    if pre_ocr and p.suffix.lower() == ".pdf":
        try:
            from ..docio.ocr.ocrmypdf import make_searchable_pdf
            src_for_parse = make_searchable_pdf(str(p), lang=settings.OCR_LANG)
        except (subprocess.CalledProcessError, FileNotFoundError):
            # продолжаем без pre-OCR
            pass

    # построим цепочку ридеров
    readers_chain: List[Reader] = list(readers) if readers is not None else get_readers(order=reader_order)
    
    # parse
    result: ParseResult | None = None
    for r in readers_chain:
        if r.can_handle(src_for_parse):
            result = r.parse(src_for_parse)
            if result:
                break
    if not result:
        raise RuntimeError(f"Failed to parse: {p}")
    
    # doc_id + IDs на блоках
    doc_id = result.doc_id or _compute_doc_id(p)
    result.doc_id = doc_id
    _ensure_block_ids(doc_id, result)

    # текст: собрать постранично -> чистка колонтитулов -> нормализация
    pages_order, pages_texts, _page_to_blocks = _group_text_by_page(result.text_blocks)
    did_clean = bool(settings.CLEAN_HEADERS_FOOTERS and settings.HEADER_FOOTER_HINTS)

    if did_clean:
        # чистит колонтитулы по страницам, затем пересобирает новые блоки
        pages_texts = remove_headers_footers(pages_texts)
        blocks_clean = _rebuild_blocks_from_pages(pages_order, pages_texts)
    else:
        # без чистки: не пересобирать абзацы, чтобы не потерять meta/para_idx/is_heading
        blocks_clean = list(result.text_blocks)
        for b in blocks_clean:
            _normalize_block_text_inplace(b)

    # помечаем заголовки только там, где ридер не пометил
    if settings.USE_HEADINGS:
        for b in blocks_clean:
            if not b.is_heading:
                b.is_heading = _looks_like_heading(b.text)

    # sectionize (текст)
    blocks_struct = sectionize(blocks_clean)
    # назначаем id/doc_id чистым блокам (это новый текстовый поток)
    for b in blocks_struct:
        b.doc_id = doc_id
        b.block_id = b.block_id or f"tb_{new_id()}"

    # прокинуть section_path в нетекстовые блоки (эвристика по странице)
    _propagate_sections_to_non_text(blocks_struct, result.tables, result.images, result.formulas)

    # общая мета (уйдет в каждый чанк)
    common_meta = {
        "doc_title": p.stem,
        "lang": (base_meta or {}).get("lang"),
        "source_path": str(p.resolve()),
        "doc_slug": doc_slug,
        "doc_id": doc_id,
    } | (base_meta or {})

    # чанки через роутер
    text_chunks = chunkize(
        blocks_struct,
        base_meta=common_meta,
        strategy=chunk_strategy,       # None -> settings.CHUNK_STRATEGY
        params=chunk_params            # None -> defaults из settings
    )

    # мультимодальные чанки: таблицы, изображения, формулы
    mm_chunks: List[Chunk] = []

    # таблицы -> табличные чанки (минимальная сериализация)
    for tb in result.tables or []:
        head = (tb.caption or "").strip()
        rows = tb.data[:6] if tb.data else []
        rows_text = "\n".join(["\t".join((c or "").strip() for c in row) for row in rows])
        text = (head + "\n" + rows_text).strip() if head or rows_text else ""
        if text:
            mm_chunks.append(_make_mm_chunk(
                doc_id=doc_id, text=text, source_block_id=tb.block_id,
                page=tb.page, section_path=tb.section_path,
                modality="table", chunk_type=ChunkType.TABLE, base_meta=common_meta
            ))

    # изображения -> caption + контекст (para_idx, fallback: page)
    for ib in (result.images or []):
        # попытка скопировать локальный ассет (или разрешить относительный путь)
        copied_name = _maybe_copy_asset(ib.uri, folders["images"], source_doc_path=p)
        if copied_name:
            (ib.meta or {}).setdefault("saved_uri", f"images/{copied_name}")
        elif ib.uri:
            (ib.meta or {}).setdefault("saved_uri", ib.uri)

        caption = (ib.caption or ib.ocr_text or "").strip()

        # extra мета, которая должна попасть внутрь чанка
        img_extra: Dict[str, object] = {}
        saved_uri = (ib.meta or {}).get("saved_uri")
        if saved_uri:
            img_extra["saved_uri"] = saved_uri
        # можно протянуть bbox/width/height, если ридер наполнил
        for k in ("bbox", "width", "height"):
            v = getattr(ib, k, None)
            if v is not None:
                img_extra[k] = v

        if caption:
            mm_chunks.append(_make_mm_chunk(
                doc_id=doc_id, text=caption, source_block_id=ib.block_id,
                page=ib.page, section_path=ib.section_path,
                modality="image_caption", chunk_type=ChunkType.FIGURE,
                base_meta=common_meta, extra_meta=img_extra
            ))

        # контекст: сначала по para_idx, если нет — по странице
        ctx = _nearest_text_context_by_para_idx(blocks_struct, (ib.meta or {}), max_chars=800)
        if not ctx:
            ctx = _nearest_text_context_page(blocks_struct, ib.page, max_chars=800)
        if ctx:
            mm_chunks.append(_make_mm_chunk(
                doc_id=doc_id, text=ctx, source_block_id=ib.block_id,
                page=ib.page, section_path=ib.section_path,
                modality="image_context", chunk_type=ChunkType.FIGURE,
                base_meta=common_meta, extra_meta=img_extra
            ))

    # формулы -> latex/as_text + контекст (para_idx, fallback: page)
    for fb in (result.formulas or []):
        copied_name = _maybe_copy_asset(fb.img_uri, folders["formulas"], source_doc_path=p)
        if copied_name:
            (fb.meta or {}).setdefault("saved_uri", f"formulas/{copied_name}")
        elif fb.img_uri:
            (fb.meta or {}).setdefault("saved_uri", fb.img_uri)

        ftxt = (fb.as_text or fb.latex or fb.mathml or "").strip()

        form_extra: Dict[str, object] = {}
        saved_uri = (fb.meta or {}).get("saved_uri")
        if saved_uri:
            form_extra["saved_uri"] = saved_uri
        # опционально вытягиваем bbox
        v_bbox = getattr(fb, "bbox", None)
        if v_bbox is not None:
            form_extra["bbox"] = v_bbox

        if ftxt:
            mm_chunks.append(_make_mm_chunk(
                doc_id=doc_id, text=ftxt, source_block_id=fb.block_id,
                page=fb.page, section_path=fb.section_path,
                modality="formula", chunk_type=ChunkType.FORMULA,
                base_meta=common_meta, extra_meta=form_extra
            ))

        ctx = _nearest_text_context_by_para_idx(blocks_struct, (fb.meta or {}), max_chars=800)
        if not ctx:
            ctx = _nearest_text_context_page(blocks_struct, fb.page, max_chars=800)
        if ctx:
            mm_chunks.append(_make_mm_chunk(
                doc_id=doc_id, text=ctx, source_block_id=fb.block_id,
                page=fb.page, section_path=fb.section_path,
                modality="formula_context", chunk_type=ChunkType.FORMULA,
                base_meta=common_meta, extra_meta=form_extra
            ))

    # запись артефактов
    all_chunks = text_chunks + mm_chunks
    write_markdown_from_blocks(out_dir, blocks_struct)
    write_chunks_jsonl(out_dir, all_chunks)
    write_tables(out_dir, result.tables or [])

    # манифест
    manifest = {
        "source_path": str(p.resolve()),
        "doc_slug": doc_slug,
        "doc_id": doc_id,
        "reader_order": reader_order,
        "pre_ocr": pre_ocr,
        "out_folder": out_folder,
        "chunking": {
            "strategy": (chunk_strategy or settings.CHUNK_STRATEGY),
            "params": chunk_params or {},
        },
        "generated_at": datetime.now().isoformat(),
        "base_meta": base_meta or {},
        "readers_override": [getattr(r, "name", r.__class__.__name__) for r in readers_chain],
        "counts": {
            "text_blocks": len(blocks_struct),
            "tables": len(result.tables or []),
            "images": len(result.images or []),
            "formulas": len(result.formulas or []),
            "chunks_text": len(text_chunks),
            "chunks_multimodal": len(mm_chunks),
            "chunks_total": len(all_chunks),
        },
    }
    (out_dir / "config.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return out_dir
