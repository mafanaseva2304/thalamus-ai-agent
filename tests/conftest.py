import json
import pytest
from pathlib import Path
from thalamus.schemas.doc import TextBlock, TableBlock, ParseResult

@pytest.fixture
def sample_blocks():
    return [
        TextBlock(page=1, text="1 Общие положения", is_heading=True),
        TextBlock(page=1, text="Абзац один. Абзац два.", is_heading=False),
        TextBlock(page=2, text="1.1 Термины и определения", is_heading=True),
        TextBlock(page=2, text="Еще абзац.", is_heading=False),
    ]

@pytest.fixture
def sample_parse_result(sample_blocks):
    return ParseResult(text_blocks=sample_blocks, tables=[])

@pytest.fixture
def tmp_doc_txt(tmp_path: Path) -> Path:
    p = tmp_path / "doc.txt"
    p.write_text("Заголовок\n\nТекстовый блок.\n\nЕще блок.", encoding="utf-8")
    return p

@pytest.fixture
def tmp_doc_md(tmp_path: Path) -> Path:
    p = tmp_path / "doc.md"
    p.write_text("# Раздел\n\nПараграф текста.", encoding="utf-8")
    return p
