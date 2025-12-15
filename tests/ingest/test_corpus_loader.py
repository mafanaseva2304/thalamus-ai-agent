from pathlib import Path
import json
import pytest

from thalamus.ingest.corpus_loader import iter_doc_chunks, iter_all_chunks
from thalamus.ingest.id_canonical import chunk_id_from_text
from thalamus.schemas.ingest import ChunkRecord

def write_chunks_jsonl(dir_path: Path, rows):
    dir_path.mkdir(parents=True, exist_ok=True)
    fp = dir_path / "chunks.jsonl"
    with fp.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return fp

def test_iter_doc_chunks_ok(tmp_path: Path):
    # валидные строки + одна битая + одна без нужных ключей
    rows = [
        {"id": "local1", "text": "Hello   World", "meta": {"k": 1}},
        {"text": "Second line", "meta": {"k": 2}},               # без id — норм
        {"text": "  second   line  ", "meta": {"k": 3}},         # эквивалент, но с другой мета
        {"bad": "no"},                                           # пропуск
        "not a json",                                            # пропуск
    ]
    doc_dir = tmp_path / "docA"
    write_chunks_jsonl(doc_dir, rows)

    out = list(iter_doc_chunks(doc_dir))
    # ожидаем три записи (две валидные с text/meta и одна дубль по тексту тоже валидна)
    assert len(out) == 3
    assert all(isinstance(x, ChunkRecord) for x in out)

    # проверим детерминированный id от текста
    cid1 = chunk_id_from_text("Hello   World")
    cid2 = chunk_id_from_text("Second line")
    cid3 = chunk_id_from_text("  second   line  ")
    # равенства/неравенства
    assert out[0].id == cid1
    # порядок не гарантируем, но оба second должны совпасть после каноникализации
    cids = {o.id for o in out}
    assert cid2 in cids and cid3 in cids
    assert cid2 == cid3  # одинаковые тексты после каноникализации -> одинаковый id

def test_iter_doc_chunks_missing_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        list(iter_doc_chunks(tmp_path / "no_such_dir"))

def test_iter_all_chunks_multiple_docs(tmp_path: Path):
    # doc1
    rows1 = [
        {"text": "Alpha", "meta": {"a": 1}},
        {"text": "Beta", "meta": {"b": 2}},
    ]
    write_chunks_jsonl(tmp_path / "doc1", rows1)
    # doc2
    rows2 = [
        {"text": "Gamma", "meta": {"g": 3}},
        {"text": "Beta", "meta": {"b": 22}},  # повтор текста из doc1
    ]
    write_chunks_jsonl(tmp_path / "doc2", rows2)

    out = list(iter_all_chunks(tmp_path))
    # всего 4 записи (по файлам), но id для "Beta" повторится (это ок)
    assert len(out) == 4
    # проверим, что присутствуют все ожидаемые id
    ids = {x.id for x in out}
    assert chunk_id_from_text("Alpha") in ids
    assert chunk_id_from_text("Beta") in ids
    assert chunk_id_from_text("Gamma") in ids

def test_iter_doc_chunks_ignores_invalid_lines(tmp_path: Path):
    # все строки плохие — должна вернуться пустая итерация
    rows = [
        {"bad": "no fields"},
        "not a json",
        {},
    ]
    doc_dir = tmp_path / "docB"
    write_chunks_jsonl(doc_dir, rows)

    out = list(iter_doc_chunks(doc_dir))
    assert out == []
