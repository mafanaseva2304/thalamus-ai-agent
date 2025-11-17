import json
from pathlib import Path
from thalamus.processing.document import process_document
from thalamus.schemas.doc import ParseResult, TextBlock
from thalamus.config.settings import settings

def test_process_document_happy(tmp_path: Path, monkeypatch):
    # где писать вывод
    monkeypatch.setattr(settings, "OUT_DIR", tmp_path, raising=False)

    # распознавать заголовки вида "1 Введение"
    monkeypatch.setattr(settings, "USE_HEADINGS", True, raising=False)
    monkeypatch.setattr(settings, "HEADING_PATTERNS", [r"^\s*\d+\s"], raising=False)

    # не трогать колонтитулы в этом тесте, чтобы не влиять на порядок
    monkeypatch.setattr(settings, "CLEAN_HEADERS_FOOTERS", False, raising=False)

    src = tmp_path / "doc.txt"
    src.write_text("stub", encoding="utf-8")

    class FakeReader:
        name = "fake"
        def can_handle(self, p: str) -> bool: return True
        def parse(self, p: str) -> ParseResult:
            return ParseResult(
                text_blocks=[
                    TextBlock(page=1, text="1 Введение", is_heading=True),
                    TextBlock(page=1, text="Текст первого раздела.", is_heading=False),
                    TextBlock(page=2, text="2 Следующая глава", is_heading=True),
                    TextBlock(page=2, text="Текст второй главы.", is_heading=False),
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
    assert "fake" in cfg["readers_override"]

    # порядок блоков в Markdown (заголовки должны стать '# ...')
    md = (out_dir / "document.md").read_text(encoding="utf-8")
    order = [
        "# 1 Введение",
        "Текст первого раздела.",
        "# 2 Следующая глава",
        "Текст второй главы.",
    ]
    got_lines = [ln for ln in md.splitlines() if ln.strip()]
    it = iter(got_lines)
    for expected in order:
        assert any(expected == x for x in it), f"'{expected}' not found in order"
