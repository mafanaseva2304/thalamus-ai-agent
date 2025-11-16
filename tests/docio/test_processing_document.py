import json
from pathlib import Path

from thalamus.processing.document import process_document
from thalamus.schemas.doc import ParseResult, TextBlock
from thalamus.config.settings import settings


def test_process_document_happy(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "OUT_DIR", tmp_path, raising=False)
    src = tmp_path / "doc.txt"
    src.write_text("1 Введение\n\nЭто тестовый документ.", encoding="utf-8")

    class FakeReader:
        name = "fake"

        def can_handle(self, p: str) -> bool:
            return True

        def parse(self, p: str) -> ParseResult:
            return ParseResult(
                text_blocks=[
                    TextBlock(page=1, text="1 Введение", is_heading=True),
                    TextBlock(page=1, text="Это тестовый документ.", is_heading=False),
                ],
                tables=[],
            )

    out_dir = process_document(
        str(src),
        readers=[FakeReader()],
        base_meta={"lang": "ru"},
    )
    assert (out_dir / "document.md").exists()
    assert (out_dir / "chunks.jsonl").exists()
    cfg = json.loads((out_dir / "config.json").read_text(encoding="utf-8"))
    assert cfg["base_meta"]["lang"] == "ru"
    assert "readers_override" in cfg
    assert "fake" in cfg["readers_override"]
