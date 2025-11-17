from thalamus.docio.chunk.chunkers import sectionize, chunkize
from thalamus.schemas.doc import TextBlock

def test_sectionize_levels():
    bs = [
        TextBlock(page=1, text="1 Раздел", is_heading=True),
        TextBlock(page=1, text="текст", is_heading=False),
        TextBlock(page=1, text="1.1 Подраздел", is_heading=True),
    ]
    out = sectionize(bs)
    # у самого заголовка тоже есть section_path
    assert out[0].section_path == ["1 Раздел"]
    # у обычного текста путь до текущего раздела
    assert out[1].section_path == ["1 Раздел"]
    # вложенный заголовок
    assert out[2].section_path == ["1 Раздел", "1.1 Подраздел"]

def test_chunkize_windows(sample_blocks):
    base_meta = {"doc_title": "X", "lang": "ru"}
    chunks = chunkize(sectionize(sample_blocks), base_meta=base_meta)
    assert chunks  # не пусто
    assert any(c.meta.get("chunk_type") == "HEADING" for c in chunks)
    assert all("section_path" in c.meta for c in chunks)
