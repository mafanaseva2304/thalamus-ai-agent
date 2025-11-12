import json
from thalamus.ingest.meta_sanitize import sanitize_meta

def test_sanitize_meta_basic_primitives():
    meta = {
        "a": "x",
        "b": 123,
        "c": 1.5,
        "d": True,
        "e": None,  # должен быть отброшен
    }
    out = sanitize_meta(meta)
    assert out == {"a": "x", "b": 123, "c": 1.5, "d": True}
    assert "e" not in out

def test_sanitize_meta_lists_and_dicts():
    meta = {
        "lst": ["A", 2, {"k": 3}],
        "dct": {"u": 1, "v": "z"},
        "other": set([1, 2]),
    }
    out = sanitize_meta(meta)
    # list -> строка (по умолчанию " / ")
    assert out["lst"] == "A / 2 / {'k': 3}" or out["lst"] == "A / 2 / {\'k\': 3}"
    # dict -> JSON
    assert json.loads(out["dct"]) == {"u": 1, "v": "z"}
    # set -> str(...)
    assert out["other"] in ("{1, 2}", "{2, 1}")

def test_sanitize_meta_section_path_str_added():
    meta = {
        "section_path": ["1 Общие положения", "1.1 Термины", "Определения"],
        "x": "y",
    }
    out = sanitize_meta(meta)
    assert out["section_path_str"] == "1 Общие положения / 1.1 Термины / Определения"
    assert out["x"] == "y"
