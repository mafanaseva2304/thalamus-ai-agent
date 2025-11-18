from __future__ import annotations
from pathlib import Path
import json, csv
from typing import List
from ...schemas.doc import Chunk, TableBlock, ChunkType

def write_markdown(doc_dir: Path, chunks: List[Chunk]) -> None:
    """
    - для HEADING используем уровень, если он есть в meta.heading_level;
      иначе оцениваем по глубине section_path (>=1, <=6);
    """
    out_lines: List[str] = []
    for ch in chunks:
        meta = ch.meta or {}
        ctype = meta.get("chunk_type")
        if ctype == ChunkType.HEADING.value:
            # приоритет — heading_level из meta (оставляют, например, MarkdownReader/чанкеры)
            lvl = meta.get("heading_level")
            if not isinstance(lvl, int):
                # fallback — глубина section_path
                sp = meta.get("section_path") or []
                lvl = max(1, min(6, len(sp) if isinstance(sp, list) else 1))
            prefix = "#" * max(1, min(6, int(lvl)))
            out_lines.append(f"{prefix} {ch.text}\n")
        else:
            out_lines.append(ch.text.rstrip() + "\n")
    (doc_dir / "document.md").write_text("".join(out_lines), encoding="utf-8")

from ...schemas.doc import Chunk, TableBlock, ChunkType, TextBlock

def write_markdown_from_blocks(doc_dir: Path, blocks: List[TextBlock]) -> None:
    """markdown строго по исходной последовательности текстовых блоков
    Заголовки оставляем как в исходном тексте (не перегенерируем #),
    чтобы формулы/таблицы/изображения остались на своих местах
    """
    out_lines: List[str] = []
    for b in blocks:
        line = (b.text or "").rstrip()
        out_lines.append(line + "\n\n")
    (doc_dir / "document.md").write_text("".join(out_lines), encoding="utf-8")


def write_chunks_jsonl(doc_dir: Path, chunks: List[Chunk]) -> None:
    with (doc_dir / "chunks.jsonl").open("w", encoding="utf-8") as f:
        for ch in chunks:
            f.write(json.dumps({
                "id": ch.chunk_id,
                "text": ch.text,
                "meta": ch.meta
            }, ensure_ascii=False) + "\n")

def write_tables(doc_dir: Path, tables: List[TableBlock]) -> None:
    tdir = doc_dir / "tables"
    tdir.mkdir(parents=True, exist_ok=True)
    for i, tb in enumerate(tables, start=1):
        with (tdir / f"table_{tb.page}_{i}.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            for row in tb.data:
                writer.writerow(row)
        if tb.data:
            head = tb.data[0]
            md = ["|" + "|".join(h or "" for h in head) + "|",
                  "|" + "|".join("---" for _ in head) + "|"]
            for row in tb.data[1:]:
                md.append("|" + "|".join(row) + "|")
            (tdir / f"table_{tb.page}_{i}.md").write_text("\n".join(md), encoding="utf-8")
