import json
from pathlib import Path
from thalamus.processing.document import process_document
from thalamus.schemas.doc import ParseResult, TextBlock

def test_process_document_happy(monkeypatch, tmp_path: Path):
    src = tmp_path / "doc.txt"
    src.write_text("1 Введение\n\nЭто тестовый документ.", encoding="utf-8")

    class FakeReader:
        name = "fake"
        def can_handle(self, p): return True
        def parse(self, p):
            return ParseResult(text_blocks=[
                TextBlock(page=1, text="1 Введение", is_heading=True),
                TextBlock(page=1, text="Это тестовый документ.", is_heading=False)
            ], tables=[])

    def fake_get_readers(order: str):
        return [FakeReader()]

    monkeypatch.setattr("thalamus.docio.readers.get_readers", fake_get_readers)

    out_dir = process_document(str(src), reader_order="docling_then_fitz", base_meta={"lang":"ru"})
    assert (out_dir / "document.md").exists()
    assert (out_dir / "chunks.jsonl").exists()
    cfg = json.loads((out_dir / "config.json").read_text(encoding="utf-8"))
    assert cfg["base_meta"]["lang"] == "ru"
