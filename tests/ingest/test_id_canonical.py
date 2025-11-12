import pytest

from thalamus.ingest.id_canonical import canonicalize_text, chunk_id_from_text

@pytest.mark.parametrize(
    "inp,expected",
    [
        ("  Hello   World  ", "hello world"),
        ("\nA\tB  C\n", "a b c"),
        ("МИР   ТРУД\tМАЙ", "мир труд май"),
        ("", ""),
        ("   ", ""),
    ],
)
def test_canonicalize_text(inp, expected):
    assert canonicalize_text(inp) == expected

def test_chunk_id_stable_and_prefixed():
    t1 = "Hello   World"
    t2 = "  hello world  "
    id1 = chunk_id_from_text(t1)
    id2 = chunk_id_from_text(t2)
    assert id1 == id2                 # детерминированно и инвариантно к пробелам/регистру
    assert id1.startswith("thid:")    # корректный префикс пространства имен

def test_chunk_id_different_texts():
    id1 = chunk_id_from_text("alpha")
    id2 = chunk_id_from_text("beta")
    assert id1 != id2
