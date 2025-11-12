from __future__ import annotations
from pathlib import Path
import json, csv
from typing import List
from ...schemas.doc import Chunk, TableBlock, ChunkType

def write_markdown(doc_dir: Path, chunks: List[Chunk]) -> None:
    md = []
    for ch in chunks:
        sp = ch.meta.get("section_path") or []
        if ch.meta.get("chunk_type") == ChunkType.HEADING.value:
            label = " / ".join(sp[-3:]) if sp else ch.text
            md.append(f"\n\n# {label}\n\n")
        else:
            md.append(ch.text + "\n")
    (doc_dir / "document.md").write_text("\n".join(md), encoding="utf-8")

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
