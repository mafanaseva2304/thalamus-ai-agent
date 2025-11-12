import json
import re
import sys
import types
from pathlib import Path
import pytest

import thalamus.processing.document as docmod
from thalamus.schemas.doc import TextBlock, ParseResult


def test_slugify_basic():
    assert docmod.slugify(" My File v1.0 (draft).PDF ") == "my_file_v1.0_draft_.pdf"
    assert docmod.slugify("тест/ПДФ? name") == "name"


def test_looks_like_heading_uses_settings(monkeypatch):
    monkeypatch.setattr(
        docmod,
        "_HEADING_RE",
        [re.compile(r"^ГЛАВА\b", re.IGNORECASE), re.compile(r"^Section\b", re.IGNORECASE)],
        raising=False,
    )
    assert docmod._looks_like_heading("Глава 1. Введение")
    assert docmod._looks_like_heading("section overview")
    assert not docmod._looks_like_heading("not a heading line")


def test_rebuild_blocks_from_pages_applies_normalizers(monkeypatch):
    # Склеиваем перенос внутри одного абзаца (case-insensitive), затем нормализуем пробелы и регистр
    def _dehy(s: str) -> str:
        return re.sub(r"[Сс]о-\nпли", "сопли", s, flags=re.UNICODE)

    monkeypatch.setattr(docmod, "dehyphenate", _dehy)
    monkeypatch.setattr(docmod, "normalize_spaces", lambda s: " ".join(s.split()))
    monkeypatch.setattr(docmod, "normalize_text", lambda s: s.strip().lower())

    pages_order = [1, 2]
    pages_texts = [
        "ЗАГОЛОВОК\n\nСо-\nпли  \n  и   текст",    # два абзаца: "заголовок", "сопли и текст"
        "ещё абзац",                               # один абзац
    ]

    blocks = docmod._rebuild_blocks_from_pages(pages_order, pages_texts)
    assert len(blocks) == 3
    assert [b.page for b in blocks] == [1, 1, 2]
    assert blocks[0].text == "заголовок"
    assert blocks[1].text == "сопли и текст"
    assert blocks[2].text == "ещё абзац"
    assert all(b.is_heading is False for b in blocks)


class _FakeReaderOK:
    def __init__(self, want_path_capture=False):
        self.want_path_capture = want_path_capture
        self.seen_path = None

    def can_handle(self, path: str) -> bool:
        return True

    def parse(self, path: str):
        if self.want_path_capture:
            self.seen_path = path
        tb = [
            TextBlock(page=1, text="Header 1\nPara A", is_heading=False),
            TextBlock(page=2, text="Header 2\nPara B", is_heading=False),
        ]
        return ParseResult(text_blocks=tb, tables=[])


class _FakeReaderNoHandle:
    def can_handle(self, path: str) -> bool:
        return False

    def parse(self, path: str):
        raise AssertionError("Should not be called")


def test_process_document_happy_path(tmp_path, monkeypatch):
    # патчим OUT_DIR (инстанс-поле), а для распознавания заголовков — _HEADING_RE
    monkeypatch.setattr(docmod.settings, "OUT_DIR", tmp_path, raising=False)
    monkeypatch.setattr(
        docmod, "_HEADING_RE", [re.compile(r"^para\b", re.IGNORECASE)], raising=False
    )
    monkeypatch.setattr(docmod.settings, "MIN_WORDS_PER_CHUNK", 5, raising=False)
    monkeypatch.setattr(docmod.settings, "MAX_WORDS_PER_CHUNK", 120, raising=False)
    monkeypatch.setattr(docmod.settings, "CHUNK_OVERLAP_SENTENCES", 1, raising=False)

    # remove_headers_footers: убираем строки, начинающиеся с "Header"
    def fake_remove(pages):
        cleaned = []
        for page in pages:
            cleaned.append("\n".join([ln for ln in page.splitlines() if not ln.lower().startswith("header")]))
        return cleaned
    monkeypatch.setattr(docmod, "remove_headers_footers", fake_remove)

    # sectionize: помечаем как заголовок строки, начинающиеся с "para"
    def fake_sectionize(blocks):
        for b in blocks:
            b.is_heading = b.text.lower().startswith("para")
        return blocks
    monkeypatch.setattr(docmod, "sectionize", fake_sectionize)

    # chunkize: простое отображение
    def fake_chunkize(blocks, base_meta):
        return [
            {"text": b.text, "meta": {"page_from": b.page, "doc_title": base_meta["doc_title"], **base_meta}}
            for b in blocks
        ]
    monkeypatch.setattr(docmod, "chunkize", fake_chunkize)

    # writers: без лишних пустых строк между параграфами (для стабильных assert)
    def fake_write_md(out_dir, chunks):
        assert out_dir.is_dir()
        (out_dir / "document.md").write_text("\n".join(c["text"] for c in chunks), encoding="utf-8")
    def fake_write_jsonl(out_dir, chunks):
        p = out_dir / "chunks.jsonl"
        p.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in chunks), encoding="utf-8")
    def fake_write_tables(out_dir, tables):
        (out_dir / "tables").mkdir(exist_ok=True)
    monkeypatch.setattr(docmod, "write_markdown", fake_write_md)
    monkeypatch.setattr(docmod, "write_chunks_jsonl", fake_write_jsonl)
    monkeypatch.setattr(docmod, "write_tables", fake_write_tables)

    rdr = _FakeReaderOK()
    monkeypatch.setattr(docmod, "get_readers", lambda order: [rdr])

    p = tmp_path / "My File v1.0 (draft).pdf"
    p.write_text("pdf-bytes-mock", encoding="utf-8")

    out_dir = docmod.process_document(str(p), reader_order="docling_then_fitz", pre_ocr=False,
                                      out_folder="out_bucket", base_meta={"lang": "ru"})

    slug = docmod.slugify(p.stem)
    assert out_dir == (tmp_path / "out_bucket" / slug).resolve()
    assert (out_dir / "document.md").exists()
    assert (out_dir / "chunks.jsonl").exists()
    assert (out_dir / "tables").is_dir()
    cfg = json.loads((out_dir / "config.json").read_text(encoding="utf-8"))
    assert cfg["doc_slug"] == slug
    assert cfg["reader_order"] == "docling_then_fitz"
    assert cfg["base_meta"]["lang"] == "ru"

    md_lines = (out_dir / "document.md").read_text(encoding="utf-8").splitlines()
    assert md_lines == ["Para A", "Para B"]
    jsonl_texts = [
        (json.loads(line)["text"])
        for line in (out_dir / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert jsonl_texts == ["Para A", "Para B"]


def test_process_document_with_pre_ocr_success(tmp_path, monkeypatch):
    monkeypatch.setattr(docmod.settings, "OUT_DIR", tmp_path, raising=False)
    monkeypatch.setattr(
        docmod, "_HEADING_RE", [re.compile(r".*", re.IGNORECASE)], raising=False
    )
    monkeypatch.setattr(docmod.settings, "OCR_LANG", "rus+eng", raising=False)

    ocr_target = tmp_path / "ocr.searchable.pdf"
    fake_mod = types.SimpleNamespace(
        make_searchable_pdf=lambda src_pdf, *, lang=None, **kwargs: str(ocr_target)
    )
    monkeypatch.setitem(sys.modules, "thalamus.docio.ocr.ocrmypdf", fake_mod)

    rdr = _FakeReaderOK(want_path_capture=True)
    monkeypatch.setattr(docmod, "get_readers", lambda order: [rdr])

    p = tmp_path / "scan.pdf"
    p.write_text("pdf", encoding="utf-8")

    out_dir = docmod.process_document(str(p), pre_ocr=True)
    assert rdr.seen_path == str(ocr_target)
    assert (out_dir / "config.json").exists()


def test_process_document_with_pre_ocr_fallback_on_error(tmp_path, monkeypatch):
    monkeypatch.setattr(docmod.settings, "OUT_DIR", tmp_path, raising=False)
    monkeypatch.setattr(
        docmod, "_HEADING_RE", [re.compile(r".*", re.IGNORECASE)], raising=False
    )
    monkeypatch.setattr(docmod.settings, "OCR_LANG", "rus+eng", raising=False)

    def boom(_src, *, lang=None, **kwargs):
        import subprocess
        raise subprocess.CalledProcessError(1, "ocrmypdf")
    fake_mod = types.SimpleNamespace(make_searchable_pdf=boom)
    monkeypatch.setitem(sys.modules, "thalamus.docio.ocr.ocrmypdf", fake_mod)

    rdr = _FakeReaderOK(want_path_capture=True)
    monkeypatch.setattr(docmod, "get_readers", lambda order: [rdr])

    p = tmp_path / "scan.pdf"
    p.write_text("pdf", encoding="utf-8")

    out_dir = docmod.process_document(str(p), pre_ocr=True)
    assert rdr.seen_path == str(p)
    assert (out_dir / "config.json").exists()


def test_process_document_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        docmod.process_document(str(tmp_path / "no_such.pdf"))


def test_process_document_no_reader_can_handle(tmp_path, monkeypatch):
    monkeypatch.setattr(docmod.settings, "OUT_DIR", tmp_path, raising=False)
    p = tmp_path / "file.pdf"
    p.write_text("pdf", encoding="utf-8")

    monkeypatch.setattr(docmod, "get_readers", lambda order: [_FakeReaderNoHandle()])

    with pytest.raises(RuntimeError):
        docmod.process_document(str(p))
