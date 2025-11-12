from pathlib import Path
from thalamus.docio.writers.writers import write_markdown, write_chunks_jsonl, write_tables
from thalamus.schemas.doc import Chunk, TableBlock

def test_writers(tmp_path: Path):
    chunks = [Chunk(chunk_id="1", text="Hello", meta={"chunk_type":"TEXT","section_path":[]})]
    write_markdown(tmp_path, chunks)
    write_chunks_jsonl(tmp_path, chunks)
    assert (tmp_path / "document.md").exists()
    assert (tmp_path / "chunks.jsonl").exists()

    tb = TableBlock(page=1, caption=None, data=[["a","b"],["1","2"]])
    write_tables(tmp_path, [tb])
    assert (tmp_path / "tables" / "table_1_1.csv").exists()
